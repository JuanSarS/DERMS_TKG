# Verificación del digest — 2026-12-03

Estado: PASS formal para revisión humana; NO_ENVIADO. Revisión científica independiente pendiente.
Fuente editable digest.tex, bibliografía references.bib (referencias también dentro del TeX).
Compilación ejecutada: `tectonic docs/publication/IASAM2027_DIGEST/digest.tex --keep-logs`.

## Reglas oficiales verificadas

https://ias-am.ieee.org/2027/call-for-papers/ y https://ias-am.ieee.org/2027/author-instructions/:
digest anónimo de 3-5 páginas incluidas referencias, una columna. PDF oficial:
https://ias-am.ieee.org/2027/wp-content/uploads/sites/13/2026/05/IASAM2027_Digest_Template_Overleaf.pdf .
Portal informativo https://sci-review.com/iasam2027/upload.php: PDF máximo 8 MB;
fecha publicada 7 diciembre 2026. No se completó formulario ni aceptó copyright.

Se descargaron las plantillas Word y PDF oficiales y se inspeccionaron sus dimensiones.
La plantilla ZIP de Overleaf devolvió HTML: guardada solo en data/runtime; no utilizada.
La fuente TeX propia reproduce la especificación de la plantilla PDF: carta,
márgenes 1 pulgada, cuerpo 12 pt, interlineado 1.5, resumen 12 pt/1.2,
referencias 11 pt/1.2. Se usa Times-compatible newtx con fuentes embebidas.
No se afirma usar el ZIP oficial inaccesible. Tectonic incluido descargó su caché
TeX/fontográfica en primera compilación; no se instaló aplicación de escritorio.

## Comprobación del documento entregado

- Cuatro páginas renderizadas e inspeccionadas individualmente; bibliografía en pág. 4.
- Tamaño 44.941 bytes, página 612x792 puntos, una columna.
- Resumen: 115 palabras, inferior a 150.
- Límites de texto medidos aproximadamente x=72 a 540 pt; se corrigieron desbordamientos.
- Autor/Subject/Keywords PDF vacíos o ausentes; sin afiliación, agradecimientos, rutas locales o IDs de corrida.
- Nombres en referencias identifican fuentes bibliográficas, no autores del digest.
- Tabla I: resultados controlados canónicos, no Tabla II del manuscrito.
- Figura original esquemática de arquitectura; no se reutilizaron figuras del manuscrito.
- No se afirma replicación TYN_201, mejora calibrada, óptimo global, PV actuado ni AWS validado.

DIGEST_FACT_CHECK.csv contiene 40 comprobaciones con campo/ruta/escenario y ubicación.
Las cifras anuales provienen de EVIDENCE_FOR_DIGEST/canonical_annual_results.json;
las diarias de canonical_controlled_results.json. Porcentajes: 54/2347*100=2.3008095 y
62/2347*100=2.6416702, redondeados a dos decimales. J se redondea a seis decimales.
Ollama real se apoya en docs/validation/ollama_real_results.json y su reporte.
No hay equivalencia entre el caso público modificado y 1396 clientes del original.

## Límites de aceptación

PASS de formato no sustituye revisión humana de novedad, autoría, fuentes, anonimato contextual
y pertinencia al congreso. El manuscrito aportado tiene publicación no confirmada y no se
redistribuye. El estándar IEEE solo se consultó por metadatos; no se atribuye conformidad térmica.
Antes de enviar, revisar contenido y volver a confirmar reglas oficiales. No se realizó envío.
