from abc import ABC
from typing import Generic, List, Optional, Type, TypeVar

from pydantic import BaseModel
from sqlalchemy import or_

from services.database.connector.db import get_db

ModelType = TypeVar("ModelType")
ModelBase = TypeVar("SchemaType", bound=BaseModel)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseCrud(ABC, Generic[ModelType, CreateSchemaType, UpdateSchemaType, ModelBase]):
    def __init__(self, model: ModelType, model_base: ModelBase):
        super().__init__()
        self.model: Type[ModelType] = model
        self.model_base: Type[ModelBase] = model_base
        self.get_db = get_db

    def get(self, _id: str) -> Optional[ModelBase]:
        with self.get_db() as db:
            result = db.query(self.model).filter(self.model.id == _id).first()
            if result:
                return self.model_base.model_validate(result)

    def get_all(self) -> List[ModelType]:
        with self.get_db() as db:
            return db.query(self.model).all()

    def create(self, obj_in: CreateSchemaType) -> ModelType:
        with self.get_db() as db:
            obj = self.model(**obj_in.model_dump())
            db.add(obj)
            db.commit()
            db.refresh(obj)
            return self.model_base.model_validate(obj)

    def update(self, _id: str, obj_in: UpdateSchemaType) -> ModelBase:
        with self.get_db() as db:
            db_obj = db.query(self.model).filter(self.model.id == _id).first()
            if not db_obj:
                return None

            update_data = obj_in.model_dump(exclude_unset=True)

            for field, value in update_data.items():
                setattr(db_obj, field, value)

            db.commit()
            db.refresh(db_obj)
            return self.model_base.model_validate(db_obj)

    def delete(self, _id: str) -> bool:
        with self.get_db() as db:
            db_obj = db.query(self.model).filter(self.model.id == _id).first()
            if not db_obj:
                return False

            db.delete(db_obj)
            db.commit()
            return True

    def search(self, query: str, fields: Optional[List[str]] = None) -> List[ModelBase]:
        with self.get_db() as db:
            # Par défaut on cherche dans le champ `name`
            if not fields:
                fields = ["name"]

            # Construit dynamiquement les conditions OR
            filters = []
            for field in fields:
                column = getattr(self.model, field, None)
                if column is not None:
                    filters.append(column.ilike(f"%{query}%"))

            if not filters:
                return []

            results = db.query(self.model).filter(or_(*filters)).all()
            return [self.model_base.model_validate(r) for r in results]
