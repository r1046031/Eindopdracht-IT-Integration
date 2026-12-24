"""Put the images of a mail inside its HTML, so the HTML can be opened as a file on its own."""

import base64

from src.shared.models.email import EmailContent


def embed_images(email: EmailContent) -> str:
    html = email.html
    for image in email.inline_images:
        encoded = base64.b64encode(image.data).decode("ascii")
        html = html.replace(f"cid:{image.content_id}", f"data:{image.media_type};base64,{encoded}")
    return html
