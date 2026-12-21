"""Two orchestration paths, with identical retrieval and generation functions."""

from langchain_core.runnables import RunnableBranch, RunnableLambda, RunnablePassthrough

from docmind.answer import ABSTENTION, Answer, answer_from_hits, draft_answer, supported
from docmind.search import search


def direct(db, question):
    hits = search(db, question)
    return hits, answer_from_hits(question, hits)


def build_chain(db):
    def retrieve(question):
        return {"question": question, "hits": search(db, question)}

    def draft(state):
        return draft_answer(state["question"], state["hits"])

    def approved(state):
        answer = state["draft"]
        return answer is not None and supported(state["question"], answer)

    return (
        RunnableLambda(retrieve)
        | RunnablePassthrough.assign(draft=RunnableLambda(draft))
        | RunnableBranch(
            (approved, lambda state: (state["hits"], state["draft"])),
            lambda state: (state["hits"], Answer(ABSTENTION, ())),
        )
    )
