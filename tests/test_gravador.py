import cv2
import pytest

from conftest import criar_frames, criar_jpeg
from sistema_replay import gravador as modulo_gravador
from sistema_replay.gravador import ErroGravacao, GravadorVideo


def test_grava_mp4_com_duracao_e_fps_reais(tmp_path):
    gravador = GravadorVideo(tmp_path)
    frames = criar_frames(quantidade=41, fps=20.0)  # 2 s de imagens

    resultado = gravador.gravar(frames, "teste.mp4")

    assert resultado.caminho == tmp_path / "teste.mp4"
    assert resultado.caminho.stat().st_size == resultado.tamanho_bytes > 0
    assert resultado.codec in GravadorVideo.CODECS
    assert resultado.fps == pytest.approx(20.0, abs=0.01)
    assert resultado.total_frames == 41
    assert resultado.duracao == pytest.approx(2.05, abs=0.01)
    assert (resultado.largura, resultado.altura) == (320, 240)

    video = cv2.VideoCapture(str(resultado.caminho))
    assert video.isOpened()
    assert int(video.get(cv2.CAP_PROP_FRAME_COUNT)) == 41
    video.release()


def test_fps_e_calculado_pelos_instantes_de_captura():
    frames = criar_frames(quantidade=31, fps=15.0)
    assert GravadorVideo.calcular_fps(frames) == pytest.approx(15.0)


def test_fps_padrao_quando_instantes_sao_iguais():
    frames = [(1.0, b"a"), (1.0, b"b")]
    assert GravadorVideo.calcular_fps(frames) == GravadorVideo.FPS_PADRAO
    assert GravadorVideo.calcular_fps([]) == GravadorVideo.FPS_PADRAO


def test_redimensiona_imagens_de_tamanho_diferente(tmp_path):
    frames = criar_frames(quantidade=5) + [(200.0, criar_jpeg(largura=640, altura=480))]
    resultado = GravadorVideo(tmp_path).gravar(frames, "misto.mp4")
    assert resultado.total_frames == 6
    assert (resultado.largura, resultado.altura) == (320, 240)


def test_ignora_imagem_corrompida_no_meio(tmp_path):
    frames = criar_frames(quantidade=5)
    frames.insert(2, (100.05, b"isto nao e um jpeg"))
    resultado = GravadorVideo(tmp_path).gravar(frames, "corrompido.mp4")
    assert resultado.total_frames == 5


def test_erro_com_menos_de_duas_imagens(tmp_path):
    with pytest.raises(ErroGravacao):
        GravadorVideo(tmp_path).gravar(criar_frames(quantidade=1), "x.mp4")


def test_erro_quando_primeira_imagem_esta_corrompida(tmp_path):
    with pytest.raises(ErroGravacao):
        GravadorVideo(tmp_path).gravar([(0.0, b"lixo"), (0.1, b"lixo")], "x.mp4")


def test_erro_quando_nenhum_codec_abre(tmp_path, monkeypatch):
    class EscritorFechado:
        def __init__(self, *args):
            pass

        def isOpened(self):
            return False

        def release(self):
            pass

    monkeypatch.setattr(modulo_gravador.cv2, "VideoWriter", EscritorFechado)
    with pytest.raises(ErroGravacao, match="codec"):
        GravadorVideo(tmp_path).gravar(criar_frames(quantidade=3), "x.mp4")
    assert not (tmp_path / "x.mp4").exists()


def test_arquivo_parcial_e_removido_se_a_escrita_falhar(tmp_path, monkeypatch):
    class EscritorQuebrado:
        def __init__(self, caminho, *args):
            self.caminho = caminho
            open(caminho, "wb").write(b"parcial")

        def isOpened(self):
            return True

        def write(self, imagem):
            raise OSError("disco cheio")

        def release(self):
            pass

    monkeypatch.setattr(modulo_gravador.cv2, "VideoWriter", EscritorQuebrado)
    with pytest.raises(ErroGravacao, match="disco cheio"):
        GravadorVideo(tmp_path).gravar(criar_frames(quantidade=3), "x.mp4")
    assert not (tmp_path / "x.mp4").exists()


def test_nome_com_caminho_nao_sai_da_pasta(tmp_path):
    resultado = GravadorVideo(tmp_path / "replays").gravar(criar_frames(quantidade=3), "../fora.mp4")
    assert resultado.caminho == tmp_path / "replays" / "fora.mp4"
