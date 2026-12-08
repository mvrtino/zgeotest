# kmz-sondagens

Gera arquivos **KMZ/KML para o Google Earth** a partir de coordenadas de pontos de sondagem (SPT, trado ou qualquer outro tipo), lidas de um CSV.

- Aceita coordenadas **UTM** (E, N, fuso) ou **geográficas** (graus decimais ou graus/minutos/segundos)
- Converte UTM ↔ geográficas com `pyproj` (SIRGAS 2000 por padrão, com WGS84 como opção)
- Cria **uma pasta por tipo** de sondagem, com cor própria para o marcador e o nome
- Ao clicar no ponto, mostra as coordenadas UTM e geográficas, a data/hora e a descrição
- **Embute a foto** do furo no KMZ quando o CSV informa uma

## Instalação

```bash
git clone https://github.com/<seu-usuario>/kmz-sondagens.git
cd kmz-sondagens
pip install -e .          # ou: pip install -r requirements.txt
```

## Uso

```bash
kmz-sondagens examples/pontos_utm.csv -o "Sondagens Exemplo.kmz"
# ou, sem instalar:
python -m kmz_sondagens examples/pontos_utm.csv -o "Sondagens Exemplo.kmz"
```

Opções:

| Opção | Descrição |
|---|---|
| `-o, --saida` | Arquivo de saída. A extensão `.kml` gera KML puro; qualquer outra gera KMZ (padrão: nome do CSV com `.kmz`) |
| `-t, --titulo` | Nome exibido no painel do Google Earth (padrão: nome do arquivo de saída) |
| `--datum` | `SIRGAS2000` (padrão) ou `WGS84` |
| `--cor TIPO=aabbggrr` | Cor de um tipo no formato KML, ex.: `--cor ST=ff00ff00`. Pode ser repetida |

Cores padrão: **SPT** vermelho, **ST** azul e os demais tipos amarelo.

## Formato do CSV

Separador `,`, `;` ou tab (detectado automaticamente), codificação UTF-8.

**Coordenadas UTM**

```csv
nome,tipo,e,n,fuso,descricao,data_hora,foto
SP-01,SPT,500100.000,8500200.000,23L,Sondagem à percussão,,
ST-01,ST,500120.000,8500160.000,23L,Sondagem à trado,,fotos/st01.jpg
```

O `fuso` aceita a letra de banda (`24L`), `S`/`N` (`24S`) ou só o número, que é tratado como hemisfério sul.

**Coordenadas geográficas**

```csv
nome;tipo;lat;lon;descricao;data_hora
P-01;OUTROS;12°30'10,500"S;38°45'20,250"W;Ponto em GMS;01/01/2026 10:00
P-02;OUTROS;-12.5035;-38.7560;Ponto em graus decimais;01/01/2026 10:15
```

| Coluna | Obrigatória | Observação |
|---|---|---|
| `nome` | sim | Rótulo do ponto (ex.: `SP-01`) |
| `tipo` | sim | Define a pasta e a cor (ex.: `SPT`, `ST`) |
| `e`, `n`, `fuso` | uma das duas formas | Coordenadas UTM em metros |
| `lat`, `lon` | uma das duas formas | Graus decimais ou GMS (`S`/`W`/`O` = negativo) |
| `descricao` | não | Texto exibido no balão |
| `data_hora` | não | Texto livre |
| `foto` | não | Caminho da imagem, relativo ao CSV |

## Uso como biblioteca

```python
from kmz_sondagens import ler_csv, gerar_kmz

pontos = ler_csv("pontos.csv")
gerar_kmz(pontos, "saida.kmz", titulo="Minhas sondagens")
```

## Testes

```bash
pip install -e ".[dev]"
pytest
```

## Privacidade dos dados

Os arquivos em `examples/` usam **coordenadas fictícias**. Guarde dados reais de campo (coordenadas, endereços e fotos de clientes) fora do repositório; a pasta `dados/` e os arquivos `.kmz`/`.kml` gerados já estão no `.gitignore`.

## Licença

MIT
