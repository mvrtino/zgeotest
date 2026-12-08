"""Linha de comando: python -m kmz_sondagens pontos.csv -o saida.kmz"""
import argparse
import sys
from pathlib import Path

from .core import gerar_kml, gerar_kmz, ler_csv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="kmz-sondagens",
        description="Gera KMZ/KML para Google Earth a partir de um CSV de pontos de sondagem.")
    ap.add_argument("csv", help="CSV de entrada (separador , ; ou tab)")
    ap.add_argument("-o", "--saida", help="arquivo de saída (.kmz ou .kml)")
    ap.add_argument("-t", "--titulo", help="nome exibido no Google Earth")
    ap.add_argument("--datum", default="SIRGAS2000", choices=["SIRGAS2000", "WGS84"],
                    help="datum das coordenadas UTM (padrão: SIRGAS2000)")
    ap.add_argument("--cor", action="append", default=[], metavar="TIPO=aabbggrr",
                    help="cor KML por tipo, ex.: --cor SPT=ff0000ff (repetível)")
    a = ap.parse_args(argv)

    entrada = Path(a.csv)
    saida = Path(a.saida) if a.saida else entrada.with_suffix(".kmz")
    titulo = a.titulo or saida.stem
    cores = dict(c.split("=", 1) for c in a.cor)

    try:
        pontos = ler_csv(entrada, a.datum)
        if saida.suffix.lower() == ".kml":
            saida.write_text(gerar_kml(pontos, titulo, cores, datum=a.datum), encoding="utf-8")
        else:
            gerar_kmz(pontos, saida, titulo, cores, a.datum)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    for p in pontos:
        print(f"{p.tipo:<6} {p.nome:<10} lat {p.lat:.7f}  lon {p.lon:.7f}")
    print(f"\n{len(pontos)} ponto(s) -> {saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
