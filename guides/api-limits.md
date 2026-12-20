# Limites da API do Lume

## Requisições por minuto

Cada cliente pode enviar 60 requisições por minuto. Todas as instâncias que usam o mesmo identificador de cliente compartilham essa cota.

## Excesso de chamadas

Ao ultrapassar a cota, a API responde com HTTP 429. O cabeçalho `Retry-After` informa quantos segundos aguardar antes de repetir a operação.

## Paginação

A consulta `GET /services` retorna 20 serviços por página por padrão. O parâmetro `limit` aceita até 100 itens. Para buscar a página seguinte, envie o valor de `next_cursor` no parâmetro `cursor`.
