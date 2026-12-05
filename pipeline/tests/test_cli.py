import pytest

from megasena.__main__ import SUBCOMANDOS, principal


@pytest.mark.parametrize("comando", SUBCOMANDOS)
def test_subcomando_nao_implementado_sai_com_2(comando, capsys):
    assert principal([comando]) == 2
    assert "não implementado" in capsys.readouterr().err


def test_sem_subcomando_e_erro_de_uso():
    with pytest.raises(SystemExit) as saida:
        principal([])
    assert saida.value.code == 2
