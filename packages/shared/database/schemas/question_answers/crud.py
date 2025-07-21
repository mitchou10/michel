from shared.database.schemas.base import BaseCrud
from shared.database.schemas.question_answers.model import QuestionAnswer
from shared.database.schemas.question_answers.schema import (
    QuestionAnswerBase,
    QuestionAnswerCreate,
    QuestionAnswerUpdate,
)


class QuestionAnswerCrud(
    BaseCrud[
        QuestionAnswer, QuestionAnswerCreate, QuestionAnswerUpdate, QuestionAnswerBase
    ]
):
    def __init__(self, model=QuestionAnswer, model_base=QuestionAnswerBase):
        super().__init__(model, model_base)


questionAnswer_crud = QuestionAnswerCrud()
