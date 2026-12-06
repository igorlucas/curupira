# language: pt
Funcionalidade: Importação de talhões por arquivo geoespacial
  Como gestor agropecuário
  Quero importar arquivos GeoJSON ou KML com os polígonos dos talhões
  Para não precisar redesenhar centenas de hectares manualmente

  Cenário: Importação válida de arquivo GeoJSON
    Dado que possuo uma propriedade cadastrada e autenticada
    Quando envio um arquivo GeoJSON válido com o "Talhão 7"
    Então o sistema salva o talhão com área em hectares calculada e código 201
