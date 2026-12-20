# Publicação do Lume

## Preparação

Publique primeiro em homologação. Registre a versão da imagem atual e crie uma cópia do banco antes de aplicar migrações.

## Verificação da versão

Após a publicação, consulte `GET /health/ready`. A resposta HTTP 200 indica que o catálogo pode receber tráfego. A versão em execução aparece no campo `release`.

## Reversão

Se a nova versão falhar na verificação, interrompa a distribuição. Restaure a imagem anterior apenas se o esquema continuar compatível. Em caso de migração incompatível, acione a equipe de banco de dados.
