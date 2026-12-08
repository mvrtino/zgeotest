import zipfile
from pathlib import Path

import pytest

from kmz_sondagens.core import (Ponto, _parse_fuso, gerar_kml, gerar_kmz, geo_para_utm,
                                ler_csv, parse_dms, utm_para_geo)

EX = Path(__file__).parent.parent / "examples"


def test_parse_dms():
    assert parse_dms("10°30'00\"S") == pytest.approx(-10.5, abs=1e-9)
    assert parse_dms("40°15'36,0\"W") == pytest.approx(-40.26, abs=1e-9)
    assert parse_dms("-12.5") == -12.5
    with pytest.raises(ValueError):
        parse_dms("abc")


def test_parse_fuso():
    assert _parse_fuso("24L") == (24, True)
    assert _parse_fuso("23 S") == (23, True)
    assert _parse_fuso("18N") == (18, False)


def test_ida_e_volta():
    lat, lon = utm_para_geo(500000, 8500000, 23)
    e, n = geo_para_utm(lat, lon, 23)
    assert e == pytest.approx(500000, abs=1e-3)
    assert n == pytest.approx(8500000, abs=1e-3)
    assert lon == pytest.approx(-45.0, abs=1e-6)  # meridiano central do fuso 23


def test_ler_csv_utm_e_geo():
    utm = ler_csv(EX / "pontos_utm.csv")
    assert [p.tipo for p in utm].count("SPT") == 3
    geo = ler_csv(EX / "pontos_geograficos.csv")
    assert geo[0].lat < 0 and geo[0].lon < 0


def test_kml_tem_pastas_por_tipo():
    kml = gerar_kml(ler_csv(EX / "pontos_utm.csv"), "Teste")
    assert "<Folder><name>SPT</name>" in kml and "<Folder><name>ST</name>" in kml
    assert "<name>Teste</name>" in kml


def test_kmz_com_foto(tmp_path):
    foto = tmp_path / "f.jpg"
    foto.write_bytes(b"\xff\xd8\xff")
    p = Ponto("ST-01", "ST", -12.0, -38.0, foto=foto)
    saida = gerar_kmz([p], tmp_path / "x.kmz")
    with zipfile.ZipFile(saida) as z:
        assert set(z.namelist()) == {"doc.kml", "files/ST_ST-01.jpg"}
        assert 'src="files/ST_ST-01.jpg"' in z.read("doc.kml").decode()


def test_escape_xml():
    kml = gerar_kml([Ponto("A&B <1>", "ST", -12, -38)])
    assert "A&amp;B &lt;1&gt;" in kml
