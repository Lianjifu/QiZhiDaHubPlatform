from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    """所有响应模型的基类，支持从 ORM 实例直接构造。"""

    model_config = ConfigDict(from_attributes=True)
