# Instalação do Lume

## Pré-requisitos

O Lume é um catálogo fictício de serviços de software. Para executar o ambiente de desenvolvimento, instale Docker com o plugin Compose e reserve 2 GB de memória. A distribuição local inclui um banco de dados próprio.

## Primeiro acesso

Na pasta do projeto, execute `docker compose up -d`. Aguarde o serviço `catalog` ficar saudável e abra o painel na porta 8080. O primeiro acesso cria um espaço de trabalho vazio.

## Encerramento

Execute `docker compose stop` para interromper os serviços. O catálogo permanece no volume local e volta a ficar disponível com `docker compose start`.
