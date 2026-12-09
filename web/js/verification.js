"use strict";

const MAX_FILE_SIZE = 25 * 1024 * 1024;

const MODEL_NAMES = {
    "learning-silver": "Learning — Prata",
    "legacy-silver": "Legado — Prata",
    "legacy-gold": "Legado — Ouro",
    "legacy-diamond": "Legado — Diamante",
    "genesis": "Gênese"
};

const BASE_URL = new URL(
    "../",
    document.currentScript.src
);

const result = document.getElementById("result");
const form = document.getElementById("recognition-form");
const input = document.getElementById("recognition-id");
const fileInput = document.getElementById("document-input");
const dropZone = document.getElementById("drop-zone");

let registryPromise = null;
let operation = 0;

function loadRegistry() {
    if (!registryPromise) {
        registryPromise = fetch(
            new URL("registry.json", BASE_URL),
            { cache: "no-store" }
        )
            .then(response => {
                if (!response.ok) {
                    throw new Error(
                        "Registro oficial indisponível."
                    );
                }

                return response.json();
            })
            .then(data => {
                if (
                    data.schema_version !== 1 ||
                    !Array.isArray(data.recognitions)
                ) {
                    throw new Error(
                        "Formato de registro incompatível."
                    );
                }

                return data.recognitions;
            })
            .catch(error => {
                registryPromise = null;
                throw error;
            });
    }

    return registryPromise;
}

function createElement(tag, text, className) {
    const element = document.createElement(tag);

    if (text !== undefined) {
        element.textContent = text;
    }

    if (className) {
        element.className = className;
    }

    return element;
}

function showResult(type, title, description) {
    result.replaceChildren();

    result.className = `panel result ${type}`;
    result.hidden = false;

    result.append(
        createElement("h2", title),
        createElement("p", description)
    );

    result.focus({ preventScroll: true });

    result.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });
}

function addRow(label, value) {
    const row = createElement(
        "div",
        undefined,
        "result-row"
    );

    row.append(
        createElement("span", label),
        createElement("span", String(value))
    );

    result.append(row);
}

function addHash(hash) {
    result.append(
        createElement("div", `SHA-256\n${hash}`, "hash")
    );
}

function formatDate(value) {
    const [year, month, day] = value.split("-");

    return `${day}/${month}/${year}`;
}

function showRecognition(record, matchedFile = null) {
    const revoked = record.status === "revoked";

    if (revoked) {
        showResult(
            "warning",
            "Reconhecimento revogado",
            matchedFile
                ? "O arquivo corresponde ao original, mas o reconhecimento não está mais ativo."
                : "Este reconhecimento consta no registro oficial, mas foi revogado."
        );
    } else if (matchedFile) {
        showResult(
            "success",
            "Documento original",
            "A impressão digital do arquivo corresponde ao registro oficial da Hurtip."
        );
    } else {
        showResult(
            "success",
            "Reconhecimento registrado",
            "Este identificador corresponde a um reconhecimento ativo. Para verificar o documento, selecione o arquivo recebido."
        );
    }

    addRow(
        "Reconhecimento",
        MODEL_NAMES[record.model] || record.model
    );

    addRow("Participante", record.name);
    addRow("GitHub", `@${record.github_username}`);
    addRow("Identificador", record.recognition_id);
    addRow("Emissão", formatDate(record.issued_at));
    addRow("Responsável", record.approved_by);
    addRow("Situação", revoked ? "Revogado" : "Ativo");

    if (record.model === "genesis") {
        addRow("Edição", "01 / 01");
    }

    if (matchedFile) {
        addRow("Arquivo original", matchedFile.filename);
        addRow("Integridade", "Confirmada");

        addHash(matchedFile.sha256);
    }

    if (revoked && record.revocation) {
        addRow(
            "Revogação",
            formatDate(record.revocation.revoked_at)
        );

        addRow("Motivo", record.revocation.reason);
    }

    const evidenceTitle = createElement(
        "h3",
        "Evidências da contribuição"
    );

    result.append(evidenceTitle);

    for (const evidence of record.evidence) {
        const url = new URL(evidence);

        if (
            url.protocol !== "https:" ||
            url.hostname !== "github.com"
        ) {
            continue;
        }

        const link = createElement("a", url.pathname);

        link.href = url.href;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        const paragraph = createElement("p");
        paragraph.append(link);

        result.append(paragraph);
    }
}

async function verifyIdentifier(identifier) {
    const currentOperation = ++operation;

    identifier = identifier.trim().toUpperCase();

    if (!/^HTP-[A-Z0-9-]{1,50}$/.test(identifier)) {
        showResult(
            "danger",
            "Identificador inválido",
            "Informe um identificador Hurtip válido."
        );

        return;
    }

    showResult(
        "",
        "Consultando registro",
        "Aguarde um momento."
    );

    try {
        const records = await loadRegistry();

        if (currentOperation !== operation) {
            return;
        }

        const record = records.find(
            item => item.recognition_id === identifier
        );

        if (!record) {
            showResult(
                "warning",
                "Reconhecimento não encontrado",
                "O identificador não consta nos registros oficiais disponíveis."
            );

            return;
        }

        showRecognition(record);

    } catch (error) {
        if (currentOperation !== operation) {
            return;
        }

        showResult(
            "warning",
            "Verificação indisponível",
            "Não foi possível consultar o registro oficial."
        );
    }
}

async function calculateSHA256(file) {
    if (!window.crypto || !window.crypto.subtle) {
        throw new Error(
            "A verificação requer HTTPS ou localhost."
        );
    }

    const buffer = await file.arrayBuffer();

    const digest = await crypto.subtle.digest(
        "SHA-256",
        buffer
    );

    return Array.from(new Uint8Array(digest))
        .map(byte => byte.toString(16).padStart(2, "0"))
        .join("");
}

async function verifyDocument(file) {
    const currentOperation = ++operation;

    if (!file) {
        return;
    }

    if (!/\.(pdf|png)$/i.test(file.name)) {
        showResult(
            "danger",
            "Formato não suportado",
            "Selecione um arquivo PDF ou PNG."
        );

        return;
    }

    if (file.size === 0 || file.size > MAX_FILE_SIZE) {
        showResult(
            "danger",
            "Tamanho inválido",
            "O arquivo deve possuir entre 1 byte e 25 MB."
        );

        return;
    }

    showResult(
        "",
        "Verificando documento",
        "Calculando a impressão digital SHA-256."
    );

    try {
        const [hash, records] = await Promise.all([
            calculateSHA256(file),
            loadRegistry()
        ]);

        if (currentOperation !== operation) {
            return;
        }

        for (const record of records) {
            if (record.integrity.algorithm !== "sha256") {
                continue;
            }

            for (const [filename, metadata] of Object.entries(
                record.integrity.files
            )) {
                if (
                    metadata.sha256 === hash &&
                    metadata.size_bytes === file.size
                ) {
                    showRecognition(record, {
                        filename,
                        sha256: hash
                    });

                    return;
                }
            }
        }

        showResult(
            "danger",
            "Documento não reconhecido",
            "O arquivo não corresponde aos documentos registrados. Ele pode ter sido alterado, reexportado ou não ter sido emitido pela Hurtip."
        );

        addHash(hash);

    } catch (error) {
        if (currentOperation !== operation) {
            return;
        }

        showResult(
            "warning",
            "Verificação indisponível",
            "Não foi possível concluir a verificação. Confira sua conexão e utilize HTTPS ou localhost."
        );
    }
}

form.addEventListener("submit", event => {
    event.preventDefault();

    verifyIdentifier(input.value);
});

fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];

    fileInput.value = "";

    if (file) {
        verifyDocument(file);
    }
});

for (const eventName of ["dragenter", "dragover"]) {
    dropZone.addEventListener(eventName, event => {
        event.preventDefault();
        dropZone.classList.add("dragging");
    });
}

for (const eventName of ["dragleave", "drop"]) {
    dropZone.addEventListener(eventName, event => {
        event.preventDefault();
        dropZone.classList.remove("dragging");
    });
}

dropZone.addEventListener("drop", event => {
    const files = event.dataTransfer.files;

    if (files.length === 1) {
        verifyDocument(files[0]);
    } else {
        operation++;

        showResult(
            "warning",
            "Selecione um documento",
            "Verifique um arquivo por vez."
        );
    }
});

const parameters = new URLSearchParams(
    window.location.search
);

const identifier = parameters.get("id");

if (identifier) {
    input.value = identifier;

    verifyIdentifier(identifier);
}
