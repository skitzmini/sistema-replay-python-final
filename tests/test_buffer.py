import threading

from sistema_replay.buffer import BufferReplay


def test_buffer_comeca_vazio():
    buffer = BufferReplay(10)
    assert len(buffer) == 0
    assert buffer.obter_frames(agora=0) == []
    assert buffer.segundos_armazenados(agora=0) == 0.0


def test_buffer_mantem_apenas_os_ultimos_segundos():
    buffer = BufferReplay(duracao=10)
    for i in range(300):  # 30 s a 10 imagens por segundo
        buffer.adicionar(f"frame{i}".encode(), i / 10)

    frames = buffer.obter_frames(agora=29.9)
    assert frames[0][0] >= 29.9 - 10
    assert frames[-1][1] == b"frame299"
    assert len(frames) == 101  # de 19,9 s a 29,9 s, inclusive
    assert abs(buffer.segundos_armazenados(agora=29.9) - 10) < 1e-6


def test_buffer_preserva_ordem_de_chegada():
    buffer = BufferReplay(10)
    for i in range(5):
        buffer.adicionar(bytes([i]), float(i))
    assert [jpeg for _, jpeg in buffer.obter_frames(agora=4)] == [bytes([i]) for i in range(5)]


def test_imagens_antigas_somem_quando_a_camera_para():
    buffer = BufferReplay(10)
    buffer.adicionar(b"a", 0.0)
    buffer.adicionar(b"b", 1.0)
    assert len(buffer.obter_frames(agora=5)) == 2
    assert buffer.obter_frames(agora=60) == []  # nada de "replay" com imagens velhas


def test_obter_frames_retorna_copia():
    buffer = BufferReplay(10)
    buffer.adicionar(b"a", 0.0)
    copia = buffer.obter_frames(agora=0)
    copia.clear()
    assert len(buffer) == 1


def test_limpar():
    buffer = BufferReplay(10)
    buffer.adicionar(b"a", 0.0)
    buffer.limpar()
    assert len(buffer) == 0


def test_buffer_suporta_varias_threads():
    buffer = BufferReplay(duracao=1000)

    def produzir(base):
        for i in range(500):
            buffer.adicionar(b"x", base + i * 0.001)

    threads = [threading.Thread(target=produzir, args=(n,)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(buffer) == 2000
