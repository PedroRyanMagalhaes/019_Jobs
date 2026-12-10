# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

from src.scrapers._ats import eh_banco_talentos, eh_regiao, eh_tech, gupy_cidade, gupy_tipo, raspar_gupy

# Centro de pesquisa: além dos termos de TI, aceita engenharia/eletrônica/instrumentação científica
TERMOS_ENGENHARIA = re.compile(r"engenheir|tecnol[oó]gic|fpga|eletr[oô]nic|instrumenta|computa|software", re.I)


def _aceitar(job):
    titulo = job.get("title") or ""
    if eh_banco_talentos(titulo):
        return False
    if not (eh_regiao(gupy_cidade(job)) or gupy_tipo(job) == "remote"):
        return False
    return eh_tech(titulo, job.get("department")) or bool(TERMOS_ENGENHARIA.search(titulo))


def raspar():
    """CNPEM (Sirius/LNLS, Campinas) — Gupy 'cnpem' (pages.cnpem.br/trabalheconosco redireciona pra lá). Só TI/engenharia."""
    return raspar_gupy("CNPEM", "cnpem", _aceitar)


if __name__ == "__main__":
    print(len(raspar()))
