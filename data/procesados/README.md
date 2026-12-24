# Tablas de apoyo y serie unificada

| Archivo | Contenido |
|---|---|
| [equivalencias_centros.csv](equivalencias_centros.csv) | Nombres publicados que corresponden a un mismo centro, con motivo y confianza. |
| [plazos_garantizados.csv](plazos_garantizados.csv) | Plazo máximo de acceso garantizado, en días, de cada tipo de intervención que lo tiene. |
| [serie_unificada.csv.gz](serie_unificada.csv.gz) | Detalle de las tres fuentes en una sola tabla. |

## Plazos garantizados

`etl.py` copia `plazo_dias` en `dw.specialty.guaranteed_deadline_days`. La vista `dw.v_dashboard` ya incluye ese campo. Lo tienen 28 de los 87 tipos quirúrgicos. Las consultas externas, las pruebas diagnósticas y el resto de intervenciones quedan vacías, porque sus plazos de referencia dependen de la prioridad clínica de cada paciente y los datos no la publican.

| Plazo | Tipos | Fuente |
|---|---|---|
| 45 días | 20 grupos oncológicos | [Anexo de listas de espera, diciembre de 2016](https://govern.cat/govern/docs/2017/03/03/13/34/6e10728d-efb9-4b4a-b647-94ccb8363508.pdf), páginas 2 y 5. La página 5 enumera los 20 grupos con los mismos nombres que los datos, salvo variantes de redacción. |
| 60 días | Neoplasias de próstata y de vejiga | El mismo anexo, página 2. |
| 90 días | Cirugía coronaria y valvular abiertas | El mismo anexo, páginas 2 y 4. Se asigna a las dos que el CatSalut publica en el grupo de cirugía cardíaca. Las percutáneas se publican con las intervenciones de referencia y quedan vacías. |
| 180 días | Cataratas, prótesis de rodilla y prótesis de cadera | El mismo anexo, página 2. |
| 180 días | Reconstrucción mamaria diferida primaria | [Nota del Govern, 3/10/2022](https://govern.cat/salapremsa/notes-premsa/444902/salut-garanteix-reconstruccio-mamaria-despres-una-mastectomia-total-periode-inferior-180-dies). La incorpora la Ordre SLT/21/2023. |

La base legal es el Decret 354/2002. Su anexo 1 lo actualizaron dos órdenes, leídas en el DOGC:

- [Ordre SLT/101/2015](http://portaldogc.gencat.cat/utilsEADOP/AppJava/PdfProviderServlet?documentId=692398&type=01&language=ca_ES) (DOGC 6862, 30/04/2015). Respalda 27 de los 28 plazos. Fija los de 45 y 60 días para las intervenciones oncológicas en conjunto, así que la lista de los 20 grupos procede del anexo de 2016.
- [Ordre SLT/21/2023](https://dogc.gencat.cat/ca/document-del-dogc/?documentId=951506) (DOGC 8851, 9/02/2023), con su [corrección](https://dogc.gencat.cat/ca/document-del-dogc/?documentId=953366). Añade la reconstrucción de mama primaria al apartado D del anexo 1 y entra en vigor a los seis meses de publicarse.

La [Ordre SLT/102/2015](https://www.comb.cat/Upload/Documents/6/0/6066.PDF), que fija los plazos de referencia, excluye en el artículo 1.3 las intervenciones con plazo garantizado.

### Límites

- **Vejiga.** Lleva 60 días porque la Ordre SLT/101/2015 los fija para toda la vejiga, igual que el anexo de 2016. La [nota del Govern del 9/02/2015](https://govern.cat/gov/notes-premsa/280199/el-departament-de-salut-amplia-de-14-a-27-les-operacions-amb-temps-maxim-d-espera-garantit) los limita a la no infiltrante. Los datos no separan ambos casos y se aplica la norma publicada en el DOGC.
- **Piel.** El plazo de 45 días no cubre los epiteliomas basocelulares, según el anexo de 2016. Los datos no indican si la fila los incluye.
- **Vigencia.** Los plazos de 2015 cubren toda la serie, que empieza en 2017-06. La reconstrucción mamaria solo se publica desde 2023-11, después de quedar garantizada.
- **No mide cumplimiento.** El plazo se aplica a cada paciente y los datos dan una espera media. Una media inferior al plazo puede incluir pacientes que lo superan. En el dashboard debe presentarse como línea de referencia.
