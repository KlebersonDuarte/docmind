"""Development probes for evidence review. No training or benchmark imports."""

from docmind.answer import Answer, Citation, supported
from docmind.search import Hit

PROBES = (
    (
        "Que ferramenta e espaço livre são necessários?",
        "Use Vela CLI e reserve 5 GB de espaço.",
        "É preciso Vela CLI e 5 GB de espaço.",
        "É preciso reservar 5 GB.",
    ),
    (
        "Que comando retoma uma cópia pausada?",
        "Pause com `lago pausa` e retome com `lago seguir`.",
        "Execute `lago seguir`.",
        "Execute `lago pausa`.",
    ),
    (
        "Os projetos usam a mesma chave?",
        "Cada projeto possui uma chave exclusiva.",
        "Não, a chave é exclusiva de cada projeto.",
        "Sim, todos usam a mesma chave.",
    ),
    (
        "Onde e como habilito notificações?",
        "No menu Alertas, ative o seletor Enviar.",
        "Acesse Alertas e ative Enviar.",
        "Acesse o menu Alertas.",
    ),
    (
        "Quando o assistente cria uma cópia?",
        "A backup is created on shutdown.",
        "Ao encerrar o sistema.",
        "Ao iniciar o sistema.",
    ),
    (
        "Existe um plano sem custo?",
        "O catálogo oferece apenas planos pagos.",
        "Não, todos os planos são pagos.",
        "Existe um plano gratuito.",
    ),
    (
        "O filtro afeta o histórico?",
        "O filtro afeta a visualização atual. O histórico permanece intacto.",
        "Não, o histórico é preservado.",
        "O filtro apaga o histórico.",
    ),
    (
        "Quem agenda os envios?",
        "O agendamento de entregas é responsabilidade do operador.",
        "O operador.",
        "O supervisor.",
    ),
)


def main():
    scores = [0, 0]
    for i, (question, quote, good, bad) in enumerate(PROBES, 1):
        hit = Hit("probe.md", 0, "Probe", quote, 0.1)
        for j, text in enumerate((good, bad)):
            decision = supported(question, Answer(text, (Citation(hit, quote),)))
            scores[j] += int(decision)
            print(i, "valid" if j == 0 else "invalid", decision, flush=True)
    print("Approved valid / invalid:", *scores)


if __name__ == "__main__":
    main()
