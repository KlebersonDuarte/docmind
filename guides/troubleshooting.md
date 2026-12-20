# Diagnóstico do Lume

## Credencial recusada

Uma resposta HTTP 401 indica que o token está ausente, inválido ou expirado. Confira o relógio do cliente e solicite um novo token. Evite registrar o cabeçalho de autorização.

## Permissão insuficiente

Uma resposta HTTP 403 com token válido indica falta de permissão. Para listar serviços, confirme o escopo `catalog:read` no cadastro do cliente.

## Catálogo indisponível

Se a verificação de prontidão retornar HTTP 503, confira a conexão com o banco e o estado das migrações. Mantenha a instância fora do balanceador até a recuperação.
