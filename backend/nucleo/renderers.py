from rest_framework.renderers import JSONRenderer


class JSONRendererUTF8(JSONRenderer):
    """Declara charset=utf-8 para que clientes como PowerShell 5.1 no decodifiquen mal los acentos (A8)."""
    charset = 'utf-8'
