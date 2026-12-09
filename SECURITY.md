# Política de Segurança

A segurança do Hurtip Recognition tem como objetivo preservar a autenticidade dos reconhecimentos, a integridade dos documentos e a confiabilidade dos registros públicos.

## Escopo

Esta política abrange:

- Geradores de documentos.
- Modelos de reconhecimento.
- Registros de emissão.
- Manifestos de integridade.
- Plataforma pública de verificação.
- Processos de emissão e revogação.
- Automações de validação e publicação.

## Comunicação de vulnerabilidades

Vulnerabilidades de segurança deverão ser comunicadas de maneira responsável.

Sempre que disponível, utilize o canal privado de comunicação de vulnerabilidades do GitHub:

https://github.com/Hurtip/recognition/security

Caso o canal privado não esteja disponível, solicite um meio de comunicação reservado aos mantenedores.

Não publique detalhes que permitam explorar uma vulnerabilidade antes que ela seja analisada.

## Vulnerabilidades relevantes

Exemplos de problemas de segurança:

- Emissão não autorizada de reconhecimentos.
- Alteração indevida de registros.
- Duplicação de identificadores.
- Substituição de documentos oficiais.
- Manipulação de hashes registrados.
- Aceitação indevida de documentos adulterados.
- Falhas na identificação de reconhecimentos revogados.
- Exposição de informações privadas.
- Injeção de código na plataforma de verificação.
- Comprometimento das automações de publicação.

## Integridade criptográfica

O Hurtip Recognition utiliza SHA-256 para verificar a integridade dos documentos digitais.

Os hashes oficiais são associados aos registros de emissão.

A correspondência de um hash indica que o arquivo apresentado corresponde aos bytes do documento registrado.

Alterações, recompressões ou novas exportações poderão produzir hashes diferentes.

O SHA-256 não constitui, isoladamente, uma assinatura digital do emissor.

A confiabilidade da verificação depende também da proteção dos registros oficiais e da infraestrutura de publicação.

## Proteção dos registros

Os registros oficiais deverão ser protegidos contra alterações não autorizadas.

As alterações deverão ser submetidas à revisão e à validação antes da publicação.

Os processos administrativos deverão respeitar as permissões estabelecidas pela organização Hurtip.

Documentos demonstrativos e ambientes de testes não deverão integrar a publicação oficial.

## Privacidade

A verificação de documentos acontece diretamente no navegador.

A plataforma não deverá transmitir o conteúdo dos documentos selecionados para serviços externos.

Informações pessoais desnecessárias não deverão integrar os registros públicos.

## Resposta a incidentes

Em caso de comprometimento, os mantenedores deverão avaliar:

1. A extensão do incidente.
2. Os registros e documentos afetados.
3. A necessidade de suspender emissões.
4. A correção da vulnerabilidade.
5. A restauração da integridade dos registros.
6. A necessidade de revogação ou comunicação pública.

A resposta deverá preservar, sempre que possível, o histórico necessário para compreender o incidente.

## Limitações

A verificação criptográfica confirma a integridade dos arquivos em relação aos registros oficiais.

Ela não comprova a identidade civil da pessoa que apresenta o documento.

A proteção dos registros depende também da segurança das contas, permissões e infraestrutura utilizadas pela organização.

---

A Hurtip é do povo. De pessoas, para pessoas.
