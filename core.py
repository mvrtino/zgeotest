"""Conversão de coordenadas e geração de KML/KMZ para pontos de sondagem."""
from __future__ import annotations

import csv
import re
import zipfile
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Iterable

from pyproj import CRS, Transformer

# Cores no formato KML (aabbggrr)
CORES_PADRAO = {
    "SPT": "ff0000ff",  # vermelho
    "ST": "ffff0000",   # azul
}
COR_FALLBACK = "ff00ffff"  # amarelo
ICONE = "http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png"


@dataclass
class Ponto:
    nome: str
    tipo: str
    lat: float
    lon: float
    e: float | None = None
    n: float | None = None
    fuso: str | None = None
    descricao: str = ""
    data_hora: str = ""
    foto: Path | None = None


def crs_utm(fuso: int, sul: bool = True, datum: str = "SIRGAS2000") -> CRS:
    """CRS UTM. SIRGAS 2000 usa os EPSG 31978–31985 (fusos 18S–25S)."""
    if datum.upper() == "SIRGAS2000" and sul and 18 <= fuso <= 25:
        return CRS.from_epsg(31960 + fuso)
    return CRS.from_epsg((32700 if sul else 32600) + fuso)


def utm_para_geo(e: float, n: float, fuso: int, sul: bool = True,
                 datum: str = "SIRGAS2000") -> tuple[float, float]:
    t = Transformer.from_crs(crs_utm(fuso, sul, datum), "EPSG:4326", always_xy=True)
    lon, lat = t.transform(e, n)
    return lat, lon


def geo_para_utm(lat: float, lon: float, fuso: int, sul: bool = True,
                 datum: str = "SIRGAS2000") -> tuple[float, float]:
    t = Transformer.from_crs("EPSG:4326", crs_utm(fuso, sul, datum), always_xy=True)
    return t.transform(lon, lat)


def fuso_de_lon(lon: float) -> int:
    return int((lon + 180) // 6) + 1


_DMS = re.compile(r"""^\s*(-)?\s*(\d+(?:[.,]\d+)?)\s*[°º]?\s*
                      (?:(\d+(?:[.,]\d+)?)\s*['′]?\s*)?
                      (?:(\d+(?:[.,]\d+)?)\s*(?:"|″|'')?\s*)?
                      ([NSEWLO])?\s*$""", re.X | re.I)


def parse_dms(valor: str | float) -> float:
    """Aceita graus decimais ('-10.5') ou GMS ('10°30'00"S', '-40°15'36"')."""
    if isinstance(valor, (int, float)):
        return float(valor)
    s = valor.strip()
    try:
        return float(s.replace(",", "."))
    except ValueError:
        pass
    m = _DMS.match(s)
    if not m:
        raise ValueError(f"Coordenada não reconhecida: {valor!r}")
    neg, g, mi, se, hem = m.groups()
    f = lambda x: float(x.replace(",", ".")) if x else 0.0
    dec = f(g) + f(mi) / 60 + f(se) / 3600
    if neg or (hem and hem.upper() in "SWO"):
        dec = -dec
    return dec


def _parse_fuso(fuso: str) -> tuple[int, bool]:
    """'24L', '24S', '23 L', '24' -> (numero, sul?). Banda C–M = hemisfério sul."""
    m = re.match(r"^\s*(\d{1,2})\s*([A-Za-z])?\s*$", str(fuso))
    if not m:
        raise ValueError(f"Fuso inválido: {fuso!r}")
    num, letra = int(m.group(1)), (m.group(2) or "S").upper()
    sul = letra == "S" or ("C" <= letra <= "M")
    return num, sul


def ler_csv(caminho: str | Path, datum: str = "SIRGAS2000") -> list[Ponto]:
    """Lê um CSV com colunas:
    nome, tipo, e, n, fuso   (coordenadas UTM)  OU  nome, tipo, lat, lon
    Opcionais: descricao, data_hora, foto (caminho relativo ao CSV).
    """
    caminho = Path(caminho)
    pontos: list[Ponto] = []
    with open(caminho, newline="", encoding="utf-8-sig") as fh:
        amostra = fh.read(2048)
        fh.seek(0)
        dialeto = csv.Sniffer().sniff(amostra, delimiters=",;\t")
        for i, row in enumerate(csv.DictReader(fh, dialect=dialeto), start=2):
            row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
            nome = row.get("nome") or f"P-{i - 1:02d}"
            tipo = (row.get("tipo") or "OUTROS").upper()
            foto = row.get("foto")
            foto_path = (caminho.parent / foto) if foto else None
            if row.get("e") and row.get("n"):
                if not row.get("fuso"):
                    raise ValueError(f"Linha {i}: coordenada UTM sem coluna 'fuso'")
                e = float(row["e"].replace(",", "."))
                n = float(row["n"].replace(",", "."))
                num, sul = _parse_fuso(row["fuso"])
                lat, lon = utm_para_geo(e, n, num, sul, datum)
                fuso = row["fuso"]
            elif row.get("lat") and row.get("lon"):
                lat, lon = parse_dms(row["lat"]), parse_dms(row["lon"])
                num = fuso_de_lon(lon)
                e, n = geo_para_utm(lat, lon, num, lat < 0, datum)
                fuso = f"{num}{'S' if lat < 0 else 'N'}"
            else:
                raise ValueError(f"Linha {i}: informe e/n/fuso ou lat/lon")
            pontos.append(Ponto(nome, tipo, lat, lon, e, n, fuso,
                                row.get("descricao", ""), row.get("data_hora", ""),
                                foto_path))
    return pontos


def _estilo(tipo: str, cor: str) -> str:
    return (f'<Style id="{escape(tipo)}"><IconStyle><color>{cor}</color><scale>1.1</scale>'
            f'<Icon><href>{ICONE}</href></Icon></IconStyle>'
            f'<LabelStyle><color>{cor}</color><scale>0.9</scale></LabelStyle></Style>')


def _placemark(p: Ponto, foto_kmz: str | None, datum: str) -> str:
    linhas = [f"<b>{escape(p.nome)}</b>"]
    if p.descricao:
        linhas.append(escape(p.descricao))
    if p.e is not None:
        linhas.append(f"UTM {escape(str(p.fuso))} ({escape(datum)}): "
                      f"E {p.e:.3f} m | N {p.n:.3f} m")
    linhas.append(f"Lat: {p.lat:.7f} | Lon: {p.lon:.7f}")
    if p.data_hora:
        linhas.append(f"Data/hora: {escape(p.data_hora)}")
    if foto_kmz:
        linhas.append(f'<img src="{foto_kmz}" width="320">')
    desc = "<br>".join(linhas)
    return (f"<Placemark><name>{escape(p.nome)}</name><styleUrl>#{escape(p.tipo)}</styleUrl>"
            f"<description><![CDATA[{desc}]]></description>"
            f"<Point><coordinates>{p.lon:.8f},{p.lat:.8f},0</coordinates></Point></Placemark>")


def gerar_kml(pontos: Iterable[Ponto], titulo: str = "Sondagens",
              cores: dict[str, str] | None = None, fotos: dict[str, str] | None = None,
              datum: str = "SIRGAS2000") -> str:
    """Gera o KML com uma pasta por tipo de sondagem."""
    pontos = list(pontos)
    cores = {**CORES_PADRAO, **(cores or {})}
    fotos = fotos or {}
    tipos = list(dict.fromkeys(p.tipo for p in pontos))
    estilos = "".join(_estilo(t, cores.get(t, COR_FALLBACK)) for t in tipos)
    pastas = []
    for t in tipos:
        pms = "\n".join(_placemark(p, fotos.get(p.nome), datum)
                        for p in pontos if p.tipo == t)
        pastas.append(f"<Folder><name>{escape(t)}</name>\n{pms}\n</Folder>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            f"<name>{escape(titulo)}</name>\n{estilos}\n" + "\n".join(pastas) +
            "\n</Document></kml>\n")


def gerar_kmz(pontos: Iterable[Ponto], saida: str | Path, titulo: str = "Sondagens",
              cores: dict[str, str] | None = None, datum: str = "SIRGAS2000") -> Path:
    """Gera o KMZ, embutindo as fotos dos pontos que tiverem uma."""
    pontos = list(pontos)
    saida = Path(saida)
    fotos: dict[str, str] = {}
    for p in pontos:
        if p.foto:
            if not p.foto.exists():
                raise FileNotFoundError(f"Foto não encontrada para {p.nome}: {p.foto}")
            seguro = re.sub(r"[^\w.-]", "_", f"{p.tipo}_{p.nome}")
            fotos[p.nome] = f"files/{seguro}{p.foto.suffix.lower()}"
    kml = gerar_kml(pontos, titulo, cores, fotos, datum)
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc.kml", kml)
        for p in pontos:
            if p.nome in fotos:
                z.write(p.foto, fotos[p.nome])
    return saida
