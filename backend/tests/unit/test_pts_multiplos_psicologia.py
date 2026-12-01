from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest

from app.db.repositories.pts import (
    PTSValidationError,
    normalizar_modalidade,
    usuario_permite_multiplo_pts,
    validar_regras_multiplo_pts,
)


def _make_user(cd_tip_presta=None, nm_tip_presta=None, ds_especialidade=None):
    prestador = None
    if cd_tip_presta is not None or nm_tip_presta is not None:
        prestador = SimpleNamespace(cd_tip_presta=cd_tip_presta, nm_tip_presta=nm_tip_presta)
    return SimpleNamespace(
        id_usuario=42,
        prestador=prestador,
        ds_especialidade=ds_especialidade,
    )


def _make_pts_existente(id_pts=1, ds_modalidade="INDIVIDUAL", cd_terapia="100", ds_terapia="PSICOTERAPIA", ds_tipo="Individual", fl_finalizado=1):
    terapia = SimpleNamespace(
        cd_terapia=cd_terapia,
        ds_terapia=ds_terapia,
        ds_tipo_atendimento=ds_tipo,
    )
    return SimpleNamespace(
        id_pts=id_pts,
        ds_modalidade=ds_modalidade,
        fl_finalizado=fl_finalizado,
        terapias_indicadas=[terapia],
    )


def _mock_db_with_existing(existentes):
    db = MagicMock()
    q = db.query.return_value
    q.options.return_value = q
    q.filter.return_value = q
    q.all.return_value = existentes
    return db


def test_normalizar_modalidade():
    assert normalizar_modalidade("Individual") == "INDIVIDUAL"
    assert normalizar_modalidade("01") == "INDIVIDUAL"
    assert normalizar_modalidade("Grupo 4") == "GRUPO"
    assert normalizar_modalidade("Dupla") == "GRUPO"
    assert normalizar_modalidade(None) == "PADRAO"


def test_usuario_permite_multiplo_pts_apenas_psicologia():
    psi_cod = _make_user(cd_tip_presta=10, nm_tip_presta="PSICOLOGO")
    psi_nome = _make_user(ds_especialidade="Psicologia")
    fono = _make_user(cd_tip_presta=12, nm_tip_presta="FONOAUDIOLOGO")
    psp = _make_user(cd_tip_presta=16, nm_tip_presta="PSICOPEDAGOGA")

    assert usuario_permite_multiplo_pts(psi_cod) is True
    assert usuario_permite_multiplo_pts(psi_nome) is True
    assert usuario_permite_multiplo_pts(fono) is False
    assert usuario_permite_multiplo_pts(psp) is False


def test_psicologa_pode_criar_segundo_pts_grupo_com_terapia_diferente():
    user = _make_user(cd_tip_presta=10, nm_tip_presta="PSICOLOGO")
    existente = _make_pts_existente(
        id_pts=10,
        ds_modalidade="INDIVIDUAL",
        cd_terapia="100",
        ds_terapia="PSICOTERAPIA",
        ds_tipo="Individual",
    )
    db = _mock_db_with_existing([existente])

    # Não deve levantar exceção
    validar_regras_multiplo_pts(
        db,
        cd_paciente="999",
        vigencia="2026-11",
        id_usuario=42,
        user=user,
        terapias_itens=[("200", "PSICOTERAPIA SONORO-MUSICAL", "Grupo 4")],
        id_pts_atual=None,
    )


def test_bloqueia_mesmo_item_terapia_no_segundo_pts():
    user = _make_user(cd_tip_presta=10, nm_tip_presta="PSICOLOGO")
    existente = _make_pts_existente(
        id_pts=10,
        ds_modalidade="INDIVIDUAL",
        cd_terapia="100",
        ds_terapia="PSICOTERAPIA",
        ds_tipo="Individual",
    )
    db = _mock_db_with_existing([existente])

    with pytest.raises(PTSValidationError, match="mesmo item de terapia"):
        validar_regras_multiplo_pts(
            db,
            cd_paciente="999",
            vigencia="2026-11",
            id_usuario=42,
            user=user,
            terapias_itens=[("100", "PSICOTERAPIA", "Grupo 4")],
            id_pts_atual=None,
        )


def test_bloqueia_segundo_pts_individual_quando_primeiro_eh_individual():
    user = _make_user(cd_tip_presta=10, nm_tip_presta="PSICOLOGO")
    existente = _make_pts_existente(
        id_pts=10,
        ds_modalidade="INDIVIDUAL",
        cd_terapia="100",
        ds_terapia="PSICOTERAPIA",
        ds_tipo="Individual",
    )
    db = _mock_db_with_existing([existente])

    with pytest.raises(PTSValidationError, match="modalidade Individual"):
        validar_regras_multiplo_pts(
            db,
            cd_paciente="999",
            vigencia="2026-11",
            id_usuario=42,
            user=user,
            terapias_itens=[("200", "PSICOTERAPIA SONORO-MUSICAL", "Individual")],
            id_pts_atual=None,
        )


def test_bloqueia_segundo_pts_grupo_quando_primeiro_eh_grupo():
    user = _make_user(cd_tip_presta=10, nm_tip_presta="PSICOLOGO")
    existente = _make_pts_existente(
        id_pts=10,
        ds_modalidade="GRUPO",
        cd_terapia="200",
        ds_terapia="PSICOTERAPIA SONORO-MUSICAL",
        ds_tipo="Grupo 4",
    )
    db = _mock_db_with_existing([existente])

    with pytest.raises(PTSValidationError, match="mais de um PTS em Grupo"):
        validar_regras_multiplo_pts(
            db,
            cd_paciente="999",
            vigencia="2026-11",
            id_usuario=42,
            user=user,
            terapias_itens=[("300", "GRUPO DE PSICOTERAPIA", "Grupo 3")],
            id_pts_atual=None,
        )


def test_outra_especialidade_nao_pode_ter_segundo_pts():
    user = _make_user(cd_tip_presta=12, nm_tip_presta="FONOAUDIOLOGO")
    existente = _make_pts_existente(
        id_pts=10,
        ds_modalidade="INDIVIDUAL",
        cd_terapia="100",
        ds_terapia="FONOTERAPIA",
        ds_tipo="Individual",
    )
    db = _mock_db_with_existing([existente])

    with pytest.raises(PTSValidationError, match="Apenas profissionais de Psicologia"):
        validar_regras_multiplo_pts(
            db,
            cd_paciente="999",
            vigencia="2026-11",
            id_usuario=42,
            user=user,
            terapias_itens=[("200", "FONO GRUPO", "Grupo 4")],
            id_pts_atual=None,
        )
