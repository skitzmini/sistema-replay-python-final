import os
import threading
import time

import cv2
from flask import Flask, Response, flash, redirect, render_template, url_for

from camera import Camera
from replay import Replay


app = Flask(__name__)
app.secret_key = "chave-simples-do-projeto"
PASTA_REPLAYS = os.path.join(app.static_folder, "replays")

camera = Camera()
replay = Replay(PASTA_REPLAYS)
replays_salvos = []


def capturar_para_buffer():
    while camera.ativa:
        frame = camera.capturar_frame()
        if frame is not None:
            replay.adicionar_frame(frame)
        time.sleep(1 / camera.fps)


@app.route("/")
def inicio():
    return render_template("index.html", camera_ativa=camera.ativa, replays=replays_salvos)


@app.route("/salvar-replay", methods=["POST"])
def salvar_replay():
    informacoes = replay.salvar_replay()
    if informacoes is None:
        flash("Ainda não há frames para salvar. Confira se a câmera está funcionando.", "erro")
    else:
        replays_salvos.insert(0, informacoes)
        flash(f"{informacoes['nome']} foi salvo com sucesso!", "sucesso")
    return redirect(url_for("inicio"))


@app.route("/video-feed")
def video_feed():
    def gerar_imagens():
        while camera.ativa:
            frame = camera.capturar_frame()
            if frame is not None:
                sucesso, imagem = cv2.imencode(".jpg", frame)
                if sucesso:
                    yield (b"--quadro\r\nContent-Type: image/jpeg\r\n\r\n" + imagem.tobytes() + b"\r\n")
            time.sleep(1 / camera.fps)

    return Response(gerar_imagens(), mimetype="multipart/x-mixed-replace; boundary=quadro")


if __name__ == "__main__":
    if camera.iniciar_camera():
        thread_buffer = threading.Thread(target=capturar_para_buffer, daemon=True)
        thread_buffer.start()
        print("Câmera iniciada. Abra http://localhost:5000 no navegador.")
    else:
        print("Câmera não encontrada. O site abrirá, mas será preciso conectar uma câmera para gravar.")

    try:
        app.run(debug=False, use_reloader=False)
    finally:
        camera.parar_camera()
