from pydantic import BaseModel, ConfigDict


class CatPicture(BaseModel):
    """The cat of the day. The mail links to the image, so only its URL and size travel."""

    model_config = ConfigDict(frozen=True)

    url: str
    width: int
    height: int
