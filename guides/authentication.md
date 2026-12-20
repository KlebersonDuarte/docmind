# Autenticação do Lume

## Emissão de credenciais

No painel, abra Integrações e escolha Criar cliente. Para consultar o catálogo, selecione o escopo `catalog:read`. O segredo aparece uma única vez e deve ser guardado no gerenciador de segredos.

## Acesso à API

Envie as credenciais do cliente ao endpoint `POST /oauth/token`. O token de acesso é válido por 15 minutos. Nas consultas, use o cabeçalho `Authorization` com o esquema Bearer.

## Rotação

Ao substituir o segredo do cliente, atualize a configuração da aplicação e valide a emissão de um novo token antes de revogar o segredo antigo.
