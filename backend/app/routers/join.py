"""'Join from your phone' - the network address and a QR code, used when presenting to an audience."""
import io

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ..config import PUBLIC_URL

router = APIRouter(prefix="/join", tags=["System"])


@router.get("", summary="The address other people on the network can open")
def join_info():
    return {"url": PUBLIC_URL}


@router.get("/qr.svg", summary="QR code for the network address", response_class=Response)
def join_qr():
    if not PUBLIC_URL:
        raise HTTPException(404, "The site isn't shared on the network (start it with scripts/present.py)")
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(PUBLIC_URL, image_factory=qrcode.image.svg.SvgPathFillImage, box_size=12, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})
