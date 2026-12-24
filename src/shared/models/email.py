from pydantic import BaseModel, ConfigDict


class InlineImage(BaseModel):
    """An image that travels with the mail; the HTML shows it with src="cid:<content_id>"."""

    model_config = ConfigDict(frozen=True)

    content_id: str
    media_type: str
    data: bytes


class EmailContent(BaseModel):
    """A finished mail, without its sender and recipients."""

    model_config = ConfigDict(frozen=True)

    subject: str
    html: str
    plain_text: str
    inline_images: tuple[InlineImage, ...] = ()
