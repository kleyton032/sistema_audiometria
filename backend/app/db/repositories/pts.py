from sqlalchemy.orm import Session
from datetime import datetime

from app.db.models import (
    PTS,
    PTSDiagPrincipal,
    PTSDiagArea,
    PTSDiagTerapeutico,
    PTSCerTerapia,
    PTSCondutaMed,
    PTSCondutaMulti,
    PTSInstrumento,
    PTSObjetivo,
    PTSTerapia,
    PsiAvaliacao,
    PsiProtocolo,
    PsiItem,
)
from app.schemas.pts import PTSCreate

def calcular_vigencia() -> str:
    """Retorna a vigência atual no formato YYYY-MM.

    Regra:
    - Vigência 05: rege de maio a outubro do mesmo ano
    - Vigência 11: rege de novembro a abril do ano seguinte
    """
    now = datetime.now()
    if 5 <= now.month <= 10:
        # Maio a Outubro → vigência de maio do ano corrente
        return f"{now.year}-05"
    elif now.month >= 11:
        # Novembro e Dezembro → vigência de novembro do ano corrente
        return f"{now.year}-11"
    else:
        # Janeiro a Abril → vigência de novembro do ano anterior
        return f"{now.year - 1}-11"


def pts_to_dict(pts: PTS) -> dict:
    """Serializa um objeto PTS (com seus filhos) para o formato esperado pelo frontend."""
    # Monta objetivos agrupados por especialidade
    objetivos: dict = {}
    vazio = lambda: {"objetivo": None, "descricao": None, "status": None, "motivo": None}
    for obj in pts.objetivos:
        esp = obj.ds_especialidade
        if esp not in objetivos:
            objetivos[esp] = {
                "anterior": [vazio(), vazio(), vazio()],
                "atual":    [vazio(), vazio(), vazio()],
                "outros_atual": None,
            }
        idx = (obj.nr_item or 1) - 1
        if 0 <= idx <= 2:
            objetivo_val = obj.ds_outros if (getattr(obj, "ds_outros", None) and idx == 2) else obj.ds_objetivo
            objetivos[esp][obj.ds_momento][idx] = {
                "objetivo": objetivo_val,
                "descricao": obj.ds_descricao,
                "status":   obj.ds_status,
                "motivo":   obj.ds_motivo,
            }
            
        if obj.ds_momento == "atual" and idx == 2 and getattr(obj, "ds_outros", None):
            objetivos[esp]["outros_atual"] = obj.ds_outros

    return {
        "id_pts":        pts.id_pts,
        "id_usuario":    pts.id_usuario,
        "usuario_especialidade": (pts.usuario.prestador.nm_tip_presta if pts.usuario and pts.usuario.prestador else (pts.usuario.ds_especialidade if pts.usuario else None)),
        "usuario_conselho": (pts.usuario.prestador.ds_conselho if pts.usuario and pts.usuario.prestador else "Conselho"),
        "usuario_nr_conselho": (pts.usuario.prestador.ds_codigo_conselho if pts.usuario and pts.usuario.prestador else (pts.usuario.nr_conselho if pts.usuario else None)),
        "fl_finalizado": getattr(pts, "fl_finalizado", 0) or 0,
        "ds_vigencia":   pts.ds_vigencia,
        "ds_modalidade": getattr(pts, "ds_modalidade", None),
        # Campos escalares do formulário
        "queixa_principal":          pts.ds_queixa_principal,
        "def_associada_visual":      bool(pts.fl_def_visual),
        "def_associada_intelectual": bool(pts.fl_def_intelectual),
        "def_associada_fisica":      bool(pts.fl_def_fisica),
        "def_associada_auditiva":    bool(pts.fl_def_auditiva),
        "cond_nao_se_aplica":        bool(pts.fl_cond_nao_se_aplica),
        "cond_nao_escuta":           bool(pts.fl_cond_nao_escuta),
        "cond_nao_fala":             bool(pts.fl_cond_nao_fala),
        "cond_nao_enxerga":          bool(pts.fl_cond_nao_enxerga),
        "cond_agitacao":             bool(pts.fl_cond_agitacao),
        "cond_agressividade":        bool(pts.fl_cond_agressividade),
        "cond_nao_anda":             bool(pts.fl_cond_nao_anda),
        "cond_nao_fica_sozinho":     bool(pts.fl_cond_nao_fica_sozinho),
        "cond_sem_ctrl_cervical":    bool(pts.fl_cond_sem_ctrl_cervical),
        "cond_sem_ctrl_tronco":      bool(pts.fl_cond_sem_ctrl_tronco),
        "cond_outra":                pts.ds_cond_outra,
        "opme_nao_se_aplica":        bool(pts.fl_opme_nao_se_aplica),
        "opme_cadeira":              bool(pts.fl_opme_cadeira),
        "opme_bengala":              bool(pts.fl_opme_bengala),
        "opme_muleta":               bool(pts.fl_opme_muleta),
        "opme_andador":              bool(pts.fl_opme_andador),
        "opme_protese":              bool(pts.fl_opme_protese),
        "opme_com_alta":             bool(pts.fl_opme_com_alta),
        "opme_com_baixa":            bool(pts.fl_opme_com_baixa),
        "opme_orteses":              bool(pts.fl_opme_orteses),
        "opme_outros":               pts.ds_opme_outros,
        "cer_terapias_texto":        pts.ds_cer_terapias_texto,
        "ext_nao_realiza":           bool(pts.fl_ext_nao_realiza),
        "observacoes_gerais":        pts.ds_observacoes_gerais,
        "conduta_interdisciplinar":  pts.ds_conduta_interdisciplinar,
        "intervencao_prazo":         pts.ds_intervencao_prazo,
        "intervencao_descricao":     pts.ds_intervencao_descricao,
        "prog_nao_se_aplica":        bool(pts.fl_prog_nao_se_aplica),
        "prog_glaucoma":             bool(pts.fl_prog_glaucoma),
        "prog_catarata":             bool(pts.fl_prog_catarata),
        "prog_alem_olhar":           bool(pts.fl_prog_alem_olhar),
        "prog_zika":                 bool(pts.fl_prog_zika),
        "prog_apoio_familiar":       bool(pts.fl_prog_apoio_familiar),
        "prog_tea":                  bool(pts.fl_prog_tea),
        "prog_intervencao_precoce":  bool(pts.fl_prog_intervencao_precoce),
        "prog_rop":                  bool(pts.fl_prog_rop),
        "prog_pronas_tea":           bool(pts.fl_prog_pronas_tea),
        "prog_pronas_doencas_raras": bool(pts.fl_prog_pronas_doencas_raras),
        "pts_nao_concluido":         bool(pts.fl_nao_concluido),
        "pts_vigencia":              pts.ds_vigencia,
        "dt_criacao":                pts.dt_criacao.strftime('%d/%m/%Y %H:%M:%S') if pts.dt_criacao else None,
        # Listas
        "diagnosticos_principais": [
            r.ds_diagnostico for r in sorted(pts.diagnosticos_principais, key=lambda x: x.nr_ordem)
        ],
        "diagnosticos_area": {r.ds_area: r.ds_diagnostico for r in pts.diagnosticos_area},
        "grau_area":         {r.ds_area: r.ds_grau        for r in pts.diagnosticos_area},
        "diagnosticos_terapeuticos": [
            r.ds_diagnostico for r in sorted(pts.diagnosticos_terapeuticos, key=lambda x: x.nr_ordem)
        ],
        "cer_terapias": [
            r.ds_diagnostico for r in sorted(pts.cer_terapias, key=lambda x: x.nr_ordem)
        ],
        "conduta_avaliacao_medica": [
            r.ds_especialidade for r in sorted(pts.condutas_medicas, key=lambda x: x.nr_ordem)
        ],
        "conduta_multidisciplinar": [
            r.ds_item for r in sorted(pts.condutas_multi, key=lambda x: x.nr_ordem)
        ],
        "instrumentos": [
            {
                "cd_instrumento": r.cd_instrumento,
                "ds_instrumento": r.ds_instrumento,
                "ds_calculo": r.ds_calculo,
            }
            for r in sorted(pts.instrumentos, key=lambda x: x.nr_ordem)
        ],
        "terapias_indicadas": [
            {
                "key": i + 1,
                "cd_terapia":       r.cd_terapia,
                "terapia":          r.ds_terapia,
                "tipo_atendimento": r.ds_tipo_atendimento,
                "periodicidade":    r.ds_periodicidade,
                "qtde_sessoes":     r.nr_qtde_sessoes,
            }
            for i, r in enumerate(sorted(pts.terapias_indicadas, key=lambda x: x.nr_ordem))
        ],
        "objetivos": objetivos,
    }


def get_pts_by_id(db: Session, id_pts: int) -> PTS | None:
    from sqlalchemy.orm import joinedload
    return (
        db.query(PTS)
        .options(
            joinedload(PTS.diagnosticos_principais),
            joinedload(PTS.diagnosticos_area),
            joinedload(PTS.diagnosticos_terapeuticos),
            joinedload(PTS.cer_terapias),
            joinedload(PTS.condutas_medicas),
            joinedload(PTS.condutas_multi),
            joinedload(PTS.instrumentos),
            joinedload(PTS.objetivos),
            joinedload(PTS.terapias_indicadas),
        )
        .filter(PTS.id_pts == id_pts)
        .first()
    )


class PTSValidationError(Exception):
    """Erro de regra de negócio ao salvar/atualizar/finalizar um PTS."""


def usuario_permite_multiplo_pts(user) -> bool:
    """
    Define quais especialidades podem elaborar até 2 PTS ativos por paciente
    na mesma vigência (1 Individual + 1 em Grupo).
    Escopo atual: Psicologia (cd_tip_presta = 10 ou especialidade contendo PSICOLOG).
    """
    if not user:
        return False
    prestador = getattr(user, "prestador", None)
    if prestador is not None:
        if getattr(prestador, "cd_tip_presta", None) == 10:
            return True
        nm_tip = (getattr(prestador, "nm_tip_presta", None) or "").upper()
        if "PSICOLOG" in nm_tip:
            return True
    ds_esp = (getattr(user, "ds_especialidade", None) or "").upper()
    return "PSICOLOG" in ds_esp


def normalizar_modalidade(tipo_atendimento: str | None) -> str:
    """
    Classifica o tipo de atendimento da terapia em 'INDIVIDUAL', 'GRUPO' ou 'PADRAO'.
    'Individual' / '01' -> 'INDIVIDUAL'
    'Dupla', 'Grupo 3'..'Grupo 10' / '02'..'10' -> 'GRUPO'
    """
    val = (tipo_atendimento or "").strip().upper()
    if not val:
        return "PADRAO"
    if val in ("INDIVIDUAL", "01"):
        return "INDIVIDUAL"
    return "GRUPO"


def _modalidade_de_pts(pts_obj: PTS) -> str:
    """Resolve a modalidade de um PTS existente (coluna DS_MODALIDADE ou 1ª terapia)."""
    mod = (getattr(pts_obj, "ds_modalidade", None) or "").strip().upper()
    if mod in ("INDIVIDUAL", "GRUPO"):
        return mod
    for t in getattr(pts_obj, "terapias_indicadas", []) or []:
        if t.ds_tipo_atendimento:
            return normalizar_modalidade(t.ds_tipo_atendimento)
    return "PADRAO"


def _extrair_terapias_payload(pts_data: PTSCreate) -> list[tuple[str | None, str | None, str | None]]:
    """Extrai (cd_terapia, ds_terapia, tipo_atendimento) das terapias preenchidas no payload."""
    itens: list[tuple[str | None, str | None, str | None]] = []
    for t in pts_data.terapias_indicadas or []:
        if t.cd_terapia or t.terapia:
            itens.append((
                str(t.cd_terapia).strip() if t.cd_terapia is not None else None,
                t.terapia,
                t.tipo_atendimento,
            ))
    return itens


def get_restricoes_terapia_pts(
    db: Session,
    cd_paciente: str,
    vigencia: str,
    id_usuario: int,
    user=None,
    id_pts_excluir: int | None = None,
) -> dict:
    """
    Retorna os PTS finalizados do profissional para o paciente na vigência,
    listando os códigos de terapia e modalidades já utilizados (para blindagem no 2º PTS).
    """
    from sqlalchemy.orm import joinedload

    q = (
        db.query(PTS)
        .options(joinedload(PTS.terapias_indicadas))
        .filter(
            PTS.cd_paciente == str(cd_paciente),
            PTS.ds_vigencia == vigencia,
            PTS.id_usuario == id_usuario,
            PTS.fl_ativo == 1,
            PTS.fl_finalizado == 1,
        )
    )
    if id_pts_excluir is not None and id_pts_excluir > 0:
        q = q.filter(PTS.id_pts != id_pts_excluir)

    rows = q.order_by(PTS.dt_criacao.asc(), PTS.id_pts.asc()).all()

    pts_finalizados: list[dict] = []
    cd_terapias_usadas: list[str] = []
    ds_terapias_usadas: list[str] = []
    modalidades_usadas: list[str] = []

    for row in rows:
        mod = _modalidade_de_pts(row)
        primeira_terapia = (row.terapias_indicadas or [None])[0]
        cd_t = str(primeira_terapia.cd_terapia).strip() if (primeira_terapia and primeira_terapia.cd_terapia) else None
        ds_t = primeira_terapia.ds_terapia if primeira_terapia else None
        ds_tipo = primeira_terapia.ds_tipo_atendimento if primeira_terapia else None

        pts_finalizados.append({
            "id_pts": row.id_pts,
            "ds_modalidade": mod,
            "cd_terapia": cd_t,
            "ds_terapia": ds_t,
            "ds_tipo_atendimento": ds_tipo,
        })
        if mod in ("INDIVIDUAL", "GRUPO") and mod not in modalidades_usadas:
            modalidades_usadas.append(mod)
        for t in row.terapias_indicadas or []:
            if t.cd_terapia:
                c = str(t.cd_terapia).strip()
                if c not in cd_terapias_usadas:
                    cd_terapias_usadas.append(c)
            if t.ds_terapia and t.ds_terapia not in ds_terapias_usadas:
                ds_terapias_usadas.append(t.ds_terapia)

    return {
        "permite_multiplo_pts": usuario_permite_multiplo_pts(user),
        "possui_pts_finalizado": len(pts_finalizados) > 0,
        "pts_finalizados": pts_finalizados,
        "cd_terapias_usadas": cd_terapias_usadas,
        "ds_terapias_usadas": ds_terapias_usadas,
        "modalidades_usadas": modalidades_usadas,
    }


def validar_regras_multiplo_pts(
    db: Session,
    *,
    cd_paciente: str,
    vigencia: str,
    id_usuario: int,
    user,
    terapias_itens: list[tuple[str | None, str | None, str | None]],
    id_pts_atual: int | None = None,
) -> None:
    """
    Aplica as blindagens de negócio para múltiplos PTS na mesma vigência:
    - Apenas Psicologia pode ter até 2 PTS ativos (1 Individual + 1 em Grupo).
    - Não permite repetir o mesmo item de terapia (cd_terapia) de outro PTS ativo/finalizado.
    - Não permite repetir a mesma modalidade (Individual com Individual, ou Grupo com Grupo).
    """
    from sqlalchemy.orm import joinedload

    q = (
        db.query(PTS)
        .options(joinedload(PTS.terapias_indicadas))
        .filter(
            PTS.cd_paciente == str(cd_paciente),
            PTS.ds_vigencia == vigencia,
            PTS.id_usuario == id_usuario,
            PTS.fl_ativo == 1,
        )
    )
    if id_pts_atual is not None:
        q = q.filter(PTS.id_pts != id_pts_atual)

    outros_ativos = q.all()
    if not outros_ativos:
        return

    if not usuario_permite_multiplo_pts(user):
        raise PTSValidationError(
            "Já existe um PTS ativo para este paciente nesta vigência. "
            "Apenas profissionais de Psicologia podem registrar um 2º PTS em modalidade distinta (Individual e Grupo)."
        )

    if len(outros_ativos) >= 2:
        raise PTSValidationError(
            "Limite atingido: já existem 2 PTS ativos (Individual e em Grupo) para este paciente nesta vigência."
        )

    for outro in outros_ativos:
        outro_mod = _modalidade_de_pts(outro)
        outro_cds = {
            str(t.cd_terapia).strip(): (t.ds_terapia or str(t.cd_terapia))
            for t in (outro.terapias_indicadas or [])
            if t.cd_terapia
        }
        status_label = "finalizado" if (getattr(outro, "fl_finalizado", 0) or 0) == 1 else "em andamento"

        for cd_t, ds_t, tipo_atend in terapias_itens:
            if cd_t and cd_t in outro_cds:
                nome_terapia = ds_t or outro_cds[cd_t]
                raise PTSValidationError(
                    f"Não é permitido utilizar o mesmo item de terapia: já existe um PTS {status_label} "
                    f"por você para este paciente nesta vigência com '{nome_terapia}'. "
                    "Selecione um item de agendamento/terapia diferente."
                )

            mod_atual = normalizar_modalidade(tipo_atend)
            if mod_atual in ("INDIVIDUAL", "GRUPO") and outro_mod == mod_atual:
                if outro_mod == "INDIVIDUAL":
                    raise PTSValidationError(
                        f"Já existe um PTS {status_label} na modalidade Individual para este paciente nesta vigência. "
                        "Para este 2º PTS, selecione apenas atendimento em Grupo."
                    )
                raise PTSValidationError(
                    f"Já existe um PTS {status_label} na modalidade em Grupo para este paciente nesta vigência. "
                    "Não é permitido registrar mais de um PTS em Grupo para o mesmo paciente; selecione atendimento Individual."
                )


def get_pts_status_batch(
    db: Session,
    cd_pacientes: list[str],
    vigencia: str,
    id_usuario: int,
    permite_multiplo: bool = False,
) -> dict:
    from sqlalchemy.orm import joinedload
    from app.db.models import User

    rows = (
        db.query(PTS)
        .options(
            joinedload(PTS.usuario).joinedload(User.prestador),
            joinedload(PTS.terapias_indicadas),
        )
        .filter(
            PTS.cd_paciente.in_(cd_pacientes),
            PTS.ds_vigencia == vigencia,
            PTS.fl_ativo == 1,
        )
        .order_by(PTS.dt_criacao.asc(), PTS.id_pts.asc())
        .all()
    )

    resultado = {
        cd: {
            "meu_pts": None,
            "meus_pts": [],
            "pode_criar_segundo_pts": False,
            "outros_pts": [],
        }
        for cd in cd_pacientes
    }

    for row in rows:
        if row.cd_paciente not in resultado:
            resultado[row.cd_paciente] = {
                "meu_pts": None,
                "meus_pts": [],
                "pode_criar_segundo_pts": False,
                "outros_pts": [],
            }

        if row.id_usuario == id_usuario:
            primeira_terapia = (row.terapias_indicadas or [None])[0]
            item_meu = {
                "id_pts": row.id_pts,
                "fl_finalizado": getattr(row, "fl_finalizado", 0) or 0,
                "dt_criacao": row.dt_criacao.strftime('%d/%m/%Y %H:%M') if row.dt_criacao else None,
                "ds_modalidade": _modalidade_de_pts(row),
                "cd_terapia": str(primeira_terapia.cd_terapia).strip() if (primeira_terapia and primeira_terapia.cd_terapia) else None,
                "ds_terapia": primeira_terapia.ds_terapia if primeira_terapia else None,
                "ds_tipo_atendimento": primeira_terapia.ds_tipo_atendimento if primeira_terapia else None,
            }
            resultado[row.cd_paciente]["meus_pts"].append(item_meu)
        else:
            nome = row.usuario.nm_usuario.split(' ')[0] if row.usuario and row.usuario.nm_usuario else "Profissional"
            esp = None
            if row.usuario:
                if getattr(row.usuario, "prestador", None) and row.usuario.prestador.nm_tip_presta:
                    esp = row.usuario.prestador.nm_tip_presta
                else:
                    esp = row.usuario.ds_especialidade

            resultado[row.cd_paciente]["outros_pts"].append({
                "nm_profissional": nome,
                "ds_especialidade": esp or "Especialidade não informada",
                "fl_finalizado": getattr(row, "fl_finalizado", 0) or 0,
            })

    for cd, info in resultado.items():
        meus = info["meus_pts"]
        if meus:
            # Retrocompatibilidade: prioriza rascunho em andamento, senão o mais recente finalizado
            rascunho = next((p for p in meus if p["fl_finalizado"] != 1), None)
            info["meu_pts"] = rascunho or meus[-1]
            finalizados_count = sum(1 for p in meus if p["fl_finalizado"] == 1)
            info["pode_criar_segundo_pts"] = bool(
                permite_multiplo and finalizados_count == 1 and rascunho is None and len(meus) < 2
            )

    return resultado


def _inserir_filhos(db: Session, id_pts: int, vigencia: str, pts_data: PTSCreate):
    """Apaga todos os registros filhos e reinsere com os dados atuais."""
    for model in (PTSDiagPrincipal, PTSDiagArea, PTSDiagTerapeutico, PTSCerTerapia,
                  PTSCondutaMed, PTSCondutaMulti, PTSInstrumento, PTSObjetivo, PTSTerapia):
        db.query(model).filter(model.id_pts == id_pts).delete()
    db.flush()

    for i, diag in enumerate(pts_data.diagnosticos_principais):
        db.add(PTSDiagPrincipal(id_pts=id_pts, nr_ordem=i+1, ds_diagnostico=diag))

    for area, diag in pts_data.diagnosticos_area.items():
        grau = pts_data.grau_area.get(area)
        if diag or grau:
            db.add(PTSDiagArea(id_pts=id_pts, ds_area=area, ds_diagnostico=diag, ds_grau=grau))

    for i, diag in enumerate(pts_data.diagnosticos_terapeuticos):
        db.add(PTSDiagTerapeutico(id_pts=id_pts, nr_ordem=i+1, ds_diagnostico=diag))

    for i, diag in enumerate(pts_data.cer_terapias):
        db.add(PTSCerTerapia(id_pts=id_pts, ds_grupo="unificado", nr_ordem=i+1, ds_diagnostico=diag))

    for i, cond in enumerate(pts_data.conduta_avaliacao_medica):
        db.add(PTSCondutaMed(id_pts=id_pts, nr_ordem=i+1, cd_especialidade="0", ds_especialidade=cond))

    for i, cond in enumerate(pts_data.conduta_multidisciplinar):
        db.add(PTSCondutaMulti(id_pts=id_pts, nr_ordem=i+1, cd_item="0", ds_item=cond))

    for i, terapia in enumerate(pts_data.terapias_indicadas):
        if terapia.terapia:
            db.add(PTSTerapia(
                id_pts=id_pts,
                nr_ordem=i+1,
                cd_terapia=terapia.cd_terapia or "0",
                ds_terapia=terapia.terapia,
                cd_tipo_atendimento="0",
                ds_tipo_atendimento=terapia.tipo_atendimento,
                cd_periodicidade="0",
                ds_periodicidade=terapia.periodicidade,
                nr_qtde_sessoes=terapia.qtde_sessoes
            ))

    for i, inst in enumerate(pts_data.instrumentos):
        db.add(PTSInstrumento(
            id_pts=id_pts,
            nr_ordem=i+1,
            cd_instrumento=inst.cd_instrumento,
            ds_instrumento=inst.ds_instrumento,
            ds_calculo=inst.ds_calculo,
        ))

    for esp, momentos in pts_data.objetivos.items():
        for i, obj in enumerate(momentos.anterior):
            if obj.objetivo or obj.descricao:
                db.add(PTSObjetivo(
                    id_pts=id_pts, ds_vigencia=vigencia, ds_especialidade=esp,
                    ds_momento="anterior", nr_item=i+1,
                    ds_objetivo=obj.objetivo, ds_descricao=obj.descricao,
                    ds_status=obj.status, ds_motivo=obj.motivo
                ))
        for i, obj in enumerate(momentos.atual):
            # Quando outros_atual está preenchido, o nr_item=3 é tratado
            # exclusivamente pelo bloco abaixo para evitar duplicate key
            if i == 2 and getattr(momentos, "outros_atual", None):
                continue
            if obj.objetivo or obj.descricao:
                db.add(PTSObjetivo(
                    id_pts=id_pts, ds_vigencia=vigencia, ds_especialidade=esp,
                    ds_momento="atual", nr_item=i+1,
                    ds_objetivo=obj.objetivo, ds_descricao=obj.descricao,
                    ds_status=None, ds_motivo=None
                ))
        if getattr(momentos, "outros_atual", None):
            db.add(PTSObjetivo(
                id_pts=id_pts, ds_vigencia=vigencia, ds_especialidade=esp,
                ds_momento="atual", nr_item=3,
                ds_objetivo=None, ds_descricao=None,
                ds_status=None, ds_motivo=None,
                ds_outros=momentos.outros_atual
            ))


def create_pts(db: Session, pts_data: PTSCreate, id_usuario: int, user=None) -> PTS:
    vigencia = pts_data.pts_vigencia or calcular_vigencia()
    terapias_itens = _extrair_terapias_payload(pts_data)
    modalidade = normalizar_modalidade(terapias_itens[0][2]) if terapias_itens else "PADRAO"

    if usuario_permite_multiplo_pts(user):
        # Para Psicologia: se já existe um rascunho em andamento, atualiza esse rascunho
        rascunho = db.query(PTS).filter(
            PTS.cd_paciente == pts_data.cd_paciente,
            PTS.ds_vigencia == vigencia,
            PTS.id_usuario == id_usuario,
            PTS.fl_ativo == 1,
            PTS.fl_finalizado == 0,
        ).first()
        if rascunho:
            return update_pts(db, rascunho.id_pts, pts_data, user=user)

        # Valida blindagens contra o(s) PTS já finalizado(s) antes de criar o 2º PTS
        validar_regras_multiplo_pts(
            db,
            cd_paciente=str(pts_data.cd_paciente or ""),
            vigencia=vigencia,
            id_usuario=id_usuario,
            user=user,
            terapias_itens=terapias_itens,
            id_pts_atual=None,
        )
    else:
        # Demais especialidades: mantém Upsert de 1 único PTS ativo por paciente/vigência/profissional
        existente = db.query(PTS).filter(
            PTS.cd_paciente == pts_data.cd_paciente,
            PTS.ds_vigencia == vigencia,
            PTS.id_usuario == id_usuario,
            PTS.fl_ativo == 1
        ).first()

        if existente:
            return update_pts(db, existente.id_pts, pts_data, user=user)

    db_pts = PTS(
        cd_paciente=pts_data.cd_paciente,
        nr_atendimento=pts_data.nr_atendimento,
        id_usuario=id_usuario,
        ds_vigencia=vigencia,
        ds_modalidade=modalidade,
        ds_queixa_principal=pts_data.queixa_principal,
        fl_def_visual=int(pts_data.def_associada_visual),
        fl_def_intelectual=int(pts_data.def_associada_intelectual),
        fl_def_fisica=int(pts_data.def_associada_fisica),
        fl_def_auditiva=int(pts_data.def_associada_auditiva),
        fl_cond_nao_se_aplica=int(pts_data.cond_nao_se_aplica),
        fl_cond_nao_escuta=int(pts_data.cond_nao_escuta),
        fl_cond_nao_fala=int(pts_data.cond_nao_fala),
        fl_cond_nao_enxerga=int(pts_data.cond_nao_enxerga),
        fl_cond_agitacao=int(pts_data.cond_agitacao),
        fl_cond_agressividade=int(pts_data.cond_agressividade),
        fl_cond_nao_anda=int(pts_data.cond_nao_anda),
        fl_cond_nao_fica_sozinho=int(pts_data.cond_nao_fica_sozinho),
        fl_cond_sem_ctrl_cervical=int(pts_data.cond_sem_ctrl_cervical),
        fl_cond_sem_ctrl_tronco=int(pts_data.cond_sem_ctrl_tronco),
        ds_cond_outra=pts_data.cond_outra,
        fl_opme_nao_se_aplica=int(pts_data.opme_nao_se_aplica),
        fl_opme_cadeira=int(pts_data.opme_cadeira),
        fl_opme_bengala=int(pts_data.opme_bengala),
        fl_opme_muleta=int(pts_data.opme_muleta),
        fl_opme_andador=int(pts_data.opme_andador),
        fl_opme_protese=int(pts_data.opme_protese),
        fl_opme_com_alta=int(pts_data.opme_com_alta),
        fl_opme_com_baixa=int(pts_data.opme_com_baixa),
        fl_opme_orteses=int(pts_data.opme_orteses),
        ds_opme_outros=pts_data.opme_outros,
        ds_cer_terapias_texto=pts_data.cer_terapias_texto,
        fl_ext_nao_realiza=int(pts_data.ext_nao_realiza),
        ds_observacoes_gerais=pts_data.observacoes_gerais,
        ds_conduta_interdisciplinar=pts_data.conduta_interdisciplinar,
        ds_intervencao_prazo=pts_data.intervencao_prazo,
        ds_intervencao_descricao=pts_data.intervencao_descricao,
        fl_prog_nao_se_aplica=int(pts_data.prog_nao_se_aplica),
        fl_prog_glaucoma=int(pts_data.prog_glaucoma),
        fl_prog_catarata=int(pts_data.prog_catarata),
        fl_prog_alem_olhar=int(pts_data.prog_alem_olhar),
        fl_prog_zika=int(pts_data.prog_zika),
        fl_prog_apoio_familiar=int(pts_data.prog_apoio_familiar),
        fl_prog_tea=int(pts_data.prog_tea),
        fl_prog_intervencao_precoce=int(pts_data.prog_intervencao_precoce),
        fl_prog_rop=int(pts_data.prog_rop),
        fl_prog_pronas_tea=int(pts_data.prog_pronas_tea),
        fl_prog_pronas_doencas_raras=int(pts_data.prog_pronas_doencas_raras),
        fl_nao_concluido=int(pts_data.pts_nao_concluido),
        fl_finalizado=0,
        fl_ativo=1
    )

    db.add(db_pts)
    db.flush()

    _inserir_filhos(db, db_pts.id_pts, vigencia, pts_data)
    _vincular_avaliacoes_pts(db, db_pts.id_pts, str(pts_data.cd_paciente or ""), id_usuario)

    db.commit()
    db.refresh(db_pts)
    return db_pts


def update_pts(db: Session, id_pts: int, pts_data: PTSCreate, user=None) -> PTS:
    db_pts = db.query(PTS).filter(PTS.id_pts == id_pts).first()
    if db_pts is None:
        raise ValueError(f"PTS {id_pts} não encontrado")

    vigencia = pts_data.pts_vigencia or db_pts.ds_vigencia or calcular_vigencia()
    terapias_itens = _extrair_terapias_payload(pts_data)
    modalidade = normalizar_modalidade(terapias_itens[0][2]) if terapias_itens else "PADRAO"

    if user is not None:
        validar_regras_multiplo_pts(
            db,
            cd_paciente=str(db_pts.cd_paciente or pts_data.cd_paciente or ""),
            vigencia=vigencia,
            id_usuario=db_pts.id_usuario,
            user=user,
            terapias_itens=terapias_itens,
            id_pts_atual=id_pts,
        )

    # Atualiza nr_atendimento para manter o vínculo com o atendimento atual,
    # garantindo que o status-batch encontre o PTS pelo cd_atendimento do dia.
    if pts_data.nr_atendimento:
        db_pts.nr_atendimento = pts_data.nr_atendimento

    db_pts.ds_modalidade = modalidade

    db_pts.ds_queixa_principal = pts_data.queixa_principal
    db_pts.fl_def_visual = int(pts_data.def_associada_visual)
    db_pts.fl_def_intelectual = int(pts_data.def_associada_intelectual)
    db_pts.fl_def_fisica = int(pts_data.def_associada_fisica)
    db_pts.fl_def_auditiva = int(pts_data.def_associada_auditiva)
    db_pts.fl_cond_nao_se_aplica = int(pts_data.cond_nao_se_aplica)
    db_pts.fl_cond_nao_escuta = int(pts_data.cond_nao_escuta)
    db_pts.fl_cond_nao_fala = int(pts_data.cond_nao_fala)
    db_pts.fl_cond_nao_enxerga = int(pts_data.cond_nao_enxerga)
    db_pts.fl_cond_agitacao = int(pts_data.cond_agitacao)
    db_pts.fl_cond_agressividade = int(pts_data.cond_agressividade)
    db_pts.fl_cond_nao_anda = int(pts_data.cond_nao_anda)
    db_pts.fl_cond_nao_fica_sozinho = int(pts_data.cond_nao_fica_sozinho)
    db_pts.fl_cond_sem_ctrl_cervical = int(pts_data.cond_sem_ctrl_cervical)
    db_pts.fl_cond_sem_ctrl_tronco = int(pts_data.cond_sem_ctrl_tronco)
    db_pts.ds_cond_outra = pts_data.cond_outra
    db_pts.fl_opme_nao_se_aplica = int(pts_data.opme_nao_se_aplica)
    db_pts.fl_opme_cadeira = int(pts_data.opme_cadeira)
    db_pts.fl_opme_bengala = int(pts_data.opme_bengala)
    db_pts.fl_opme_muleta = int(pts_data.opme_muleta)
    db_pts.fl_opme_andador = int(pts_data.opme_andador)
    db_pts.fl_opme_protese = int(pts_data.opme_protese)
    db_pts.fl_opme_com_alta = int(pts_data.opme_com_alta)
    db_pts.fl_opme_com_baixa = int(pts_data.opme_com_baixa)
    db_pts.fl_opme_orteses = int(pts_data.opme_orteses)
    db_pts.ds_opme_outros = pts_data.opme_outros
    db_pts.ds_cer_terapias_texto = pts_data.cer_terapias_texto
    db_pts.fl_ext_nao_realiza = int(pts_data.ext_nao_realiza)
    db_pts.ds_observacoes_gerais = pts_data.observacoes_gerais
    db_pts.ds_conduta_interdisciplinar = pts_data.conduta_interdisciplinar
    db_pts.ds_intervencao_prazo = pts_data.intervencao_prazo
    db_pts.ds_intervencao_descricao = pts_data.intervencao_descricao
    db_pts.fl_prog_nao_se_aplica = int(pts_data.prog_nao_se_aplica)
    db_pts.fl_prog_glaucoma = int(pts_data.prog_glaucoma)
    db_pts.fl_prog_catarata = int(pts_data.prog_catarata)
    db_pts.fl_prog_alem_olhar = int(pts_data.prog_alem_olhar)
    db_pts.fl_prog_zika = int(pts_data.prog_zika)
    db_pts.fl_prog_apoio_familiar = int(pts_data.prog_apoio_familiar)
    db_pts.fl_prog_tea = int(pts_data.prog_tea)
    db_pts.fl_prog_intervencao_precoce = int(pts_data.prog_intervencao_precoce)
    db_pts.fl_prog_rop = int(pts_data.prog_rop)
    db_pts.fl_prog_pronas_tea = int(pts_data.prog_pronas_tea)
    db_pts.fl_prog_pronas_doencas_raras = int(pts_data.prog_pronas_doencas_raras)
    db_pts.fl_nao_concluido = int(pts_data.pts_nao_concluido)

    db.flush()

    _inserir_filhos(db, id_pts, vigencia, pts_data)
    _vincular_avaliacoes_pts(db, id_pts, str(db_pts.cd_paciente or ""), db_pts.id_usuario)

    db.commit()
    db.refresh(db_pts)
    return db_pts


def _vincular_avaliacoes_pts(db: Session, id_pts: int, cd_paciente: str, id_usuario: int) -> None:
    """Vincula avaliações finalizadas do paciente feitas pelo mesmo profissional ao PTS."""
    if not cd_paciente or not id_usuario:
        return
    try:
        (
            db.query(PsiAvaliacao)
            .filter(
                PsiAvaliacao.cd_paciente == str(cd_paciente),
                PsiAvaliacao.id_usuario == id_usuario,
                PsiAvaliacao.ds_situacao == "FINALIZADO",
                PsiAvaliacao.id_pts.is_(None),
            )
            .update({"id_pts": id_pts}, synchronize_session=False)
        )
    except Exception:
        pass


def get_protocolos_aplicados_paciente(db: Session, cd_paciente: str, id_usuario: int) -> list[dict]:
    """
    Retorna os protocolos estruturados (Psicologia / Psicopedagogia) finalizados
    para o paciente quando aplicados pelo mesmo profissional responsável pelo PTS.
    Se o profissional aplicou mais de um protocolo diferente (ex: PAFE e PASAC,
    ou PAPE e PAHB), retorna a avaliação finalizada mais recente de cada protocolo.
    """
    from sqlalchemy.orm import joinedload

    rows = (
        db.query(PsiAvaliacao, PsiProtocolo)
        .join(PsiProtocolo, PsiProtocolo.id_protocolo == PsiAvaliacao.id_protocolo)
        .options(
            joinedload(PsiAvaliacao.resultados),
            joinedload(PsiAvaliacao.respostas),
        )
        .filter(
            PsiAvaliacao.cd_paciente == str(cd_paciente),
            PsiAvaliacao.id_usuario == id_usuario,
            PsiAvaliacao.ds_situacao == "FINALIZADO",
        )
        .order_by(
            PsiAvaliacao.dt_finalizacao.desc(),
            PsiAvaliacao.dt_clinica.desc(),
            PsiAvaliacao.id_avaliacao.desc(),
        )
        .all()
    )

    vistos: set[str] = set()
    resultado: list[dict] = []

    for avaliacao, protocolo in rows:
        codigo = (protocolo.ds_codigo or "").strip().upper()
        if not codigo or codigo in vistos:
            continue
        vistos.add(codigo)

        # Subtotais por domínio consolidados na tabela FAV_TB_PSI_RESULTADO
        dominios_list: list[dict] = []
        if avaliacao.resultados:
            for r in sorted(avaliacao.resultados, key=lambda x: x.id_resultado):
                dominios_list.append({
                    "ds_dominio": r.ds_dominio,
                    "nr_subtotal": int(r.nr_subtotal or 0),
                    "nr_maximo": int(r.nr_maximo or 0),
                })
        else:
            # Fallback caso resultados não estejam populados: calcula a partir dos itens/respostas
            itens = (
                db.query(PsiItem)
                .filter(PsiItem.id_protocolo == protocolo.id_protocolo)
                .order_by(PsiItem.nr_ordem, PsiItem.id_item)
                .all()
            )
            por_item = {resp.id_item: int(resp.nr_valor or 0) for resp in avaliacao.respostas}
            mapa_dom: dict[str, list[int]] = {}
            for item in itens:
                if item.ds_dominio not in mapa_dom:
                    mapa_dom[item.ds_dominio] = [0, 0]
                mapa_dom[item.ds_dominio][0] += por_item.get(item.id_item, 0)
                mapa_dom[item.ds_dominio][1] += 2
            for dom, (sub, maximo) in mapa_dom.items():
                dominios_list.append({
                    "ds_dominio": dom,
                    "nr_subtotal": sub,
                    "nr_maximo": maximo,
                })

        pontuacao_obtida = sum(d["nr_subtotal"] for d in dominios_list)
        pontuacao_maxima = sum(d["nr_maximo"] for d in dominios_list)
        percentual = round((pontuacao_obtida / pontuacao_maxima) * 100) if pontuacao_maxima > 0 else 0

        dt_ref = avaliacao.dt_finalizacao or avaliacao.dt_clinica or avaliacao.dt_criacao
        dt_fmt = dt_ref.strftime("%d/%m/%Y") if dt_ref else ""

        resultado.append({
            "id_avaliacao": avaliacao.id_avaliacao,
            "id_protocolo": protocolo.id_protocolo,
            "ds_codigo": codigo,
            "ds_titulo": protocolo.ds_titulo,
            "ds_escala": protocolo.ds_escala,
            "dt_avaliacao": dt_fmt,
            "pontuacao_obtida": pontuacao_obtida,
            "pontuacao_maxima": pontuacao_maxima,
            "percentual": percentual,
            "pontuacao_formatada": f"{pontuacao_obtida} / {pontuacao_maxima} pts ({percentual}%)",
            "dominios": dominios_list,
        })

    return resultado


