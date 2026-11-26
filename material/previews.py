import os
from html import escape

LIMITE_BYTES = 200_000
MAX_FILAS = 100
MAX_COLUMNAS = 20
MAX_HOJAS = 3

EXT_TEXTO = {
    '.txt', '.csv', '.md', '.json', '.xml', '.log', '.tex',
    '.py', '.js', '.html', '.css', '.sql', '.java', '.c', '.cpp',
}

ESTILO = (
    '<style>'
    'body{font-family:Arial,sans-serif;padding:1rem;color:#222}'
    'table{border-collapse:collapse;margin-bottom:1rem}'
    'td,th{border:1px solid #ccc;padding:4px 8px}'
    'img{max-width:100%}'
    '</style>'
)


def generar_vista_previa(archivo):
    """Devuelve (tipo, contenido). tipo es 'texto', 'html' o None si no hay vista previa."""
    ext = os.path.splitext(archivo.name)[1].lower()
    try:
        if ext in EXT_TEXTO:
            return 'texto', _leer_texto(archivo)
        if ext == '.docx':
            return 'html', ESTILO + _docx_a_html(archivo)
        if ext == '.xlsx':
            return 'html', ESTILO + _xlsx_a_html(archivo)
        if ext == '.pptx':
            return 'texto', _pptx_a_texto(archivo)
    except Exception:
        return None, None
    return None, None


def _leer_texto(archivo):
    with archivo.open('rb') as f:
        datos = f.read(LIMITE_BYTES)
    try:
        return datos.decode('utf-8')
    except UnicodeDecodeError:
        return datos.decode('latin-1')


def _docx_a_html(archivo):
    import mammoth
    with archivo.open('rb') as f:
        return mammoth.convert_to_html(f).value


def _xlsx_a_html(archivo):
    from openpyxl import load_workbook
    partes = []
    with archivo.open('rb') as f:
        libro = load_workbook(f, read_only=True, data_only=True)
        for hoja in libro.worksheets[:MAX_HOJAS]:
            partes.append(f'<h3>{escape(hoja.title)}</h3><table>')
            for i, fila in enumerate(hoja.iter_rows(values_only=True)):
                if i >= MAX_FILAS:
                    break
                celdas = ''.join(
                    f'<td>{escape("" if v is None else str(v))}</td>'
                    for v in fila[:MAX_COLUMNAS]
                )
                partes.append(f'<tr>{celdas}</tr>')
            partes.append('</table>')
        libro.close()
    return ''.join(partes)


def _pptx_a_texto(archivo):
    from pptx import Presentation
    with archivo.open('rb') as f:
        presentacion = Presentation(f)
        bloques = []
        for i, diapositiva in enumerate(presentacion.slides, start=1):
            textos = [
                forma.text_frame.text
                for forma in diapositiva.shapes
                if forma.has_text_frame and forma.text_frame.text.strip()
            ]
            bloques.append(f'--- Diapositiva {i} ---\n' + '\n'.join(textos))
    return '\n\n'.join(bloques)