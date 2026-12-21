"""Synthetic review tasks. The two answers in each row share the same evidence."""

from typing import NamedTuple


class Pair(NamedTuple):
    question: str
    quote: str
    accepted: str
    rejected: str


TRAIN = (
    Pair(
        "Com que comando envio o relatório?",
        "Para transmitir o relatório execute `atlas enviar`. O histórico guarda a data.",
        "Use `atlas enviar`.",
        "Use `atlas apagar`.",
    ),
    Pair(
        "O acesso é individual?",
        "O acesso pertence à equipe inteira.",
        "Não, a equipe toda tem acesso.",
        "Sim, só uma pessoa tem acesso.",
    ),
    Pair(
        "Onde fica a opção de cores?",
        "Abra Preferências e escolha Tema para editar as cores.",
        "Em Preferências, na seção Tema.",
        "Em Segurança, na seção Tema.",
    ),
    Pair(
        "Como recuperar o rascunho?",
        "Documentos não publicados ficam na pasta Rascunhos. Abra a pasta e escolha Restaurar.",
        "Abra Rascunhos e clique em Restaurar.",
        "Basta fechar o editor e reiniciar o computador.",
    ),
    Pair(
        "Quais são os formatos de exportação?",
        "A exportação aceita CSV e XML.",
        "CSV e XML.",
        "Somente CSV.",
    ),
    Pair(
        "Quais pacotes instalar para compilar?",
        "A compilação requer CMake e Ninja.",
        "Instale CMake e Ninja.",
        "Instale CMake.",
    ),
    Pair(
        "Quais dias e horários de atendimento?",
        "Atendemos aos sábados, de 8h a 12h.",
        "Sábado das 8h às 12h.",
        "Aos sábados.",
    ),
    Pair(
        "Preciso de uma conta para ler o fórum?",
        "Visitantes podem ler o fórum sem criar conta. Publicar exige login.",
        "Não, visitantes podem ler sem conta.",
        "Sim, apenas usuários autenticados podem ler.",
    ),
    Pair(
        "Quem pode apagar etiquetas?",
        "Somente o moderador pode remover etiquetas.",
        "Apenas moderadores.",
        "Todos os membros podem apagar etiquetas.",
    ),
    Pair(
        "Qual o máximo de anexos por mensagem?",
        "Há um teto de 8 anexos por mensagem.",
        "Até 8 anexos.",
        "8 anexos por semana.",
    ),
    Pair(
        "O que o ícone azul indica?",
        "Um ícone azul sinaliza sincronização pendente. Verde significa concluída.",
        "A sincronização está pendente.",
        "A sincronização já acabou.",
    ),
    Pair(
        "Quanto tempo uma tarefa fica na fila?",
        "A fila expira após 7 horas.",
        "Por 7 horas.",
        "Por 7 minutos.",
    ),
    Pair(
        "A importação suporta imagens?",
        "O importador processa textos e ignora imagens.",
        "Não. As imagens são ignoradas.",
        "Sim. As imagens são convertidas em texto.",
    ),
    Pair(
        "Como conferir o número da tarefa?",
        "Run `task show` to view the ticket number.",
        "Execute `task show`.",
        "Execute `task new`.",
    ),
    Pair(
        "Quando o recurso fica disponível?",
        "The feature is enabled after a manual approval.",
        "Após aprovação manual.",
        "A ativação é automática.",
    ),
    Pair(
        "Qual o tamanho do arquivo e seu formato?",
        "O arquivo é um PDF de 9 MB.",
        "Um PDF de 9 MB.",
        "O arquivo tem 9 MB.",
    ),
    Pair(
        "Como habilitar a prévia?",
        "Marque Prévia no menu Exibir. Salve o layout se quiser mantê-lo.",
        "No menu Exibir, marque Prévia.",
        "Reinstale o aplicativo.",
    ),
    Pair(
        "O cancelamento gera cobrança?",
        "Cancelar pelo portal não gera cobrança.",
        "Não há cobrança pelo portal.",
        "Sempre há uma taxa de serviço.",
    ),
    Pair(
        "É possível renomear uma coleção?",
        "Coleções podem ser renomeadas por seus autores.",
        "Sim, pelo autor da coleção.",
        "Não, nenhum usuário pode renomear coleções.",
    ),
    Pair(
        "Que método cria uma tarefa?",
        "Use PUT para atualizar e POST para criar uma tarefa.",
        "POST.",
        "PUT.",
    ),
)

# Separate subjects and wording for the one-time before/after comparison.
HOLDOUT = (
    Pair(
        "Como limpar a prévia armazenada?",
        "A limpeza da prévia é feita por `vista clear`. Isso não exclui arquivos.",
        "Rode `vista clear`.",
        "Rode `vista delete`.",
    ),
    Pair(
        "Quais extensões são aceitas na galeria?",
        "A galeria aceita imagens PNG e JPEG.",
        "PNG e JPEG.",
        "PNG.",
    ),
    Pair(
        "As pessoas de um grupo dividem o espaço?",
        "O armazenamento de cada membro é independente.",
        "Não, cada membro tem seu espaço.",
        "Sim, o espaço é compartilhado.",
    ),
    Pair(
        "Qual a cor do aviso de pendência?",
        "Pendências aparecem em amarelo e bloqueios em vermelho.",
        "Amarelo.",
        "Vermelho.",
    ),
    Pair(
        "Quem pode editar a escala?",
        "Only supervisors may edit the schedule.",
        "Apenas supervisores.",
        "Qualquer funcionário.",
    ),
    Pair(
        "Quanto tempo dura a reserva?",
        "A reserva é liberada após 3 dias.",
        "3 dias.",
        "3 horas.",
    ),
    Pair(
        "Preciso pagar para visualizar os mapas?",
        "A visualização dos mapas é gratuita. Baixar mapas exige assinatura.",
        "Não, a visualização é gratuita.",
        "Sim, é necessário assinar para visualizar.",
    ),
    Pair(
        "Onde salvo os gráficos e em qual formato?",
        "Gráficos são gravados em Saídas como SVG.",
        "Na pasta Saídas, em SVG.",
        "No formato SVG.",
    ),
    Pair(
        "Como autorizar um dispositivo?",
        "Selecione Dispositivos e clique em Permitir.",
        "Clique em Permitir em Dispositivos.",
        "Desligue a rede e aguarde.",
    ),
    Pair(
        "Que ação suspende um alerta?",
        "Choose Snooze to pause an alert. Dismiss closes it.",
        "Selecione Snooze.",
        "Escolha Dismiss.",
    ),
    Pair(
        "Quais dados identificam uma fatura?",
        "A identificação usa série e número.",
        "Série e número.",
        "A série.",
    ),
    Pair(
        "Qual é a capacidade de cada sala?",
        "Cada sala comporta doze pessoas.",
        "Doze pessoas por sala.",
        "Seis pessoas por sala.",
    ),
)


def examples(pairs):
    for pair in pairs:
        for text, label in ((pair.accepted, True), (pair.rejected, False)):
            yield (
                {"question": pair.question, "answer": text, "quotes": [pair.quote]},
                label,
            )
