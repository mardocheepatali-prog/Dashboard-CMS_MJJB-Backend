"""Contrôle et réduction des photos. L'image est toujours réencodée : les données cachées
(position GPS, nom de l'appareil) disparaissent et un faux fichier image est refusé."""
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from rest_framework.exceptions import ValidationError


def reduire(fichier, cote, qualite=80):
    if fichier.size > settings.TAILLE_MAX_PHOTO:
        raise ValidationError({"image": ["Cette photo dépasse 10 Mo."]})
    try:
        fichier.seek(0)
        with Image.open(fichier, formats=["JPEG", "PNG", "WEBP"]) as source:
            if source.width * source.height > 60_000_000:
                raise ValidationError({"image": ["Cette photo est trop grande."]})
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((cote, cote))
    except ValidationError:
        raise
    except Exception:
        raise ValidationError({"image": ["Ce fichier n'est pas une photo lisible (JPEG, PNG ou WebP)."]})
    propre = Image.new("RGB", image.size)
    propre.paste(image)
    sortie = BytesIO()
    propre.save(sortie, "JPEG", quality=qualite, optimize=True)
    return ContentFile(sortie.getvalue(), name="photo.jpg")
