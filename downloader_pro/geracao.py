"""Geração dos arquivos da página Editar: cortes em paralelo, montagem num vídeo só e vinhetas em cortes prontos.
É uma parte da JanelaEditor (ela herda esta classe); aqui ficam os métodos que rodam em segundo plano."""
import os
import threading

from . import avisos, cortes, juncao, lote, tema, trilha
from .arquivos import abrir_pasta, nome_livre
from .config import PASTA_CORTES
from .seletor import SeletorCortes
from .tempos import formatar_tempo

TRANSICAO_NO_CORTE = 0.5  # segundos de fade entre a vinheta e o corte, quando cada corte ganha a logo


class GeracaoEditor:
    """Métodos de geração da JanelaEditor. Usam o que ela define: video_atual, cancelado, lista, painéis,
    registrar_processo, pasta_da_aula, na_tela, modo_cancelar/modo_gerar e start_corte_thread."""

    def com_plano_b(self, gerar, usar_gpu):
        """Roda gerar(); se a placa de vídeo falhar, refaz pelo processador (mais lento, mas funciona)"""
        try:
            gerar()
        except RuntimeError:
            if not usar_gpu or self.cancelado.is_set():
                raise
            gerar(usar_gpu=False)

    def mostrar_andamento(self, texto, fracao):
        self.na_tela(self.corte_bar.set, fracao)
        self.na_tela(self.corte_label.configure, text=texto, text_color=tema.TEXTO)

    def terminar(self, texto=None, erro=False):
        if texto:
            self.na_tela(self.corte_label.configure, text=texto,
                         text_color=tema.VERMELHO_TEXTO if erro else tema.VERDE_TEXTO)
        self.na_tela(self.modo_gerar)
        self.na_tela(self.corte_bar.set, 0)

    def executar_montagem(self, trechos, pasta, opcoes, montagem):
        """Junta os trechos [(arquivo, início, fim)] num vídeo só dentro de 'pasta'"""
        caminho = None
        try:
            if self.cancelado.is_set():
                raise RuntimeError("cancelado")
            caminho = nome_livre(pasta, montagem["nome"])  # não sobrescreve uma montagem anterior
            nome = os.path.basename(caminho)
            gerar = lambda **extra: juncao.juntar_cortes(
                trechos, caminho, montagem["transicao"], ao_iniciar=lambda p: self.registrar_processo("montagem", p),
                abertura=montagem["abertura"], encerramento=montagem["encerramento"],
                duracao_imagem=montagem["duracao_imagem"],
                ao_progresso=lambda f: self.mostrar_andamento(
                    f"Montando {nome} ({len(trechos)} cortes) — {f * 100:.0f}%", f),
                **{**opcoes, **extra})
            self.com_plano_b(gerar, opcoes["usar_gpu"])
            self.terminar(f"✓ {nome} gerado em Cortes\\{os.path.basename(pasta)}")
            self.na_tela(avisos.avisar, self.raiz, f"{nome} pronto ✓", "sucesso", segundos=6)
            self.na_tela(abrir_pasta, pasta)
        except Exception as e:
            if self.cancelado.is_set():
                if caminho and os.path.exists(caminho):
                    try:
                        os.remove(caminho)  # montagem pela metade
                    except OSError:
                        pass
                self.terminar("Montagem cancelada")
                self.na_tela(avisos.avisar, self.raiz, "Montagem cancelada", "info")
                return
            self.terminar("Erro ao montar o vídeo", erro=True)
            self.na_tela(avisos.avisar, self.raiz, "Não consegui montar o vídeo", "erro", detalhes=str(e))

    def fazer_montagem(self, lista, opcoes, montagem):
        """Junta os cortes da lista (tempos do vídeo atual), na ordem dela, num vídeo só"""
        trechos = [(self.video_atual, inicio, fim) for inicio, fim, _ in lista]
        self.executar_montagem(trechos, self.pasta_da_aula(), opcoes, montagem)

    def montar_prontos(self, opcoes, montagem):
        """Junta cortes que já foram gerados (arquivos), na ordem escolhida, num vídeo só"""
        pasta = os.path.join(PASTA_CORTES, "Montagens")
        os.makedirs(pasta, exist_ok=True)
        try:
            trechos = juncao.trechos_de_arquivos(montagem["arquivos"])
        except RuntimeError as e:
            self.na_tela(avisos.avisar, self.raiz, str(e).split("\n")[0], "erro", detalhes=str(e))
            self.terminar()
            return
        self.executar_montagem(trechos, pasta, opcoes, montagem)

    # --- Só a vinheta, em cortes que já existem ---
    def so_vinheta(self):
        """Escolhe cortes prontos e gera uma cópia de cada um com a abertura e o encerramento (os originais ficam)"""
        if self.btn_corte.cget("command") != self.start_corte_thread:
            avisos.avisar(self.raiz, "Espere a geração terminar (ou cancele) antes de colocar vinhetas.", "aviso")
            return
        vinhetas = self.painel_vinhetas.opcoes()
        if not (vinhetas["abertura"] or vinhetas["encerramento"]):
            avisos.avisar(self.raiz, "Escolha a abertura e/ou o encerramento no quadro \"Vinhetas (logo)\" primeiro.",
                          "aviso")
            return
        janela = SeletorCortes(self.raiz, self.colocar_vinhetas_em, "Escolher cortes para colocar a vinheta",
                               "Cada corte escolhido vira um arquivo novo, com a vinheta. Os originais não mudam.")
        janela.janela.after(150, janela.janela.focus_force)

    def colocar_vinhetas_em(self, caminhos):
        if not caminhos:
            return
        vinhetas = self.painel_vinhetas.opcoes()  # lê de novo: pode ter mudado enquanto a janela estava aberta
        opcoes = {**self.painel_saida.opcoes(), "formato": None}  # cortes prontos já têm o formato certo
        self.modo_cancelar()
        threading.Thread(target=self.colocar_vinhetas, args=(list(caminhos), vinhetas, opcoes), daemon=True).start()

    def colocar_vinhetas(self, caminhos, vinhetas, opcoes):
        pasta = os.path.join(PASTA_CORTES, "Com vinheta")
        os.makedirs(pasta, exist_ok=True)
        total, feitos, caminho = len(caminhos), 0, None
        try:
            for i, origem in enumerate(caminhos):
                if self.cancelado.is_set():
                    raise RuntimeError("cancelado")
                nome = os.path.splitext(os.path.basename(origem))[0]
                caminho = nome_livre(pasta, nome)
                trechos = juncao.trechos_de_arquivos([origem])
                andamento = lambda f, i=i, nome=nome: self.mostrar_andamento(
                    f"Vinheta {i + 1} de {total}: {nome} — {f * 100:.0f}%", (i + f) / total)
                gerar = lambda **extra: juncao.juntar_cortes(
                    trechos, caminho, TRANSICAO_NO_CORTE, ao_iniciar=lambda p: self.registrar_processo("vinheta", p),
                    abertura=vinhetas["abertura"], encerramento=vinhetas["encerramento"],
                    duracao_imagem=vinhetas["duracao_imagem"], ao_progresso=andamento, **{**opcoes, **extra})
                self.com_plano_b(gerar, opcoes["usar_gpu"])
                feitos += 1
                caminho = None
            self.terminar(f"✓ {feitos} corte(s) com vinheta em Cortes\\Com vinheta")
            self.na_tela(avisos.avisar, self.raiz, f"{feitos} corte(s) com vinheta ✓", "sucesso", segundos=6)
            self.na_tela(abrir_pasta, pasta)
        except Exception as e:
            if caminho and os.path.exists(caminho):
                try:
                    os.remove(caminho)  # arquivo pela metade
                except OSError:
                    pass
            if self.cancelado.is_set():
                self.terminar(f"Cancelado — {feitos} de {total} com vinheta")
                self.na_tela(avisos.avisar, self.raiz, f"Cancelado: {feitos} de {total} prontos", "info")
                return
            self.terminar(f"Erro — {feitos} de {total} com vinheta", erro=True)
            self.na_tela(avisos.avisar, self.raiz, "Não consegui colocar a vinheta", "erro", detalhes=str(e))

    @staticmethod
    def duracoes_de_saida(lista, vinhetas):
        """Duração (s) final de cada corte da lista: o trecho mais a abertura e o encerramento, se houver"""
        def duracao_vinheta(chave):
            if not (vinhetas and vinhetas[chave]):
                return []
            _, inicio, fim = juncao.trecho_de_vinheta(vinhetas[chave], vinhetas["duracao_imagem"])
            return [fim - inicio]
        antes, depois = duracao_vinheta("abertura"), duracao_vinheta("encerramento")
        return [juncao.duracao_da_montagem(antes + [fim - inicio] + depois, TRANSICAO_NO_CORTE)
                for inicio, fim, _ in lista]

    def fazer_cortes(self, lista, opcoes, vinhetas=None, continuar_playlist=False):
        """Gera um arquivo para cada corte da lista, vários ao mesmo tempo, pulando os que já estão prontos.
        Com 'vinhetas' (dict do PainelVinhetas), cada corte ganha a abertura no começo e o encerramento no fim."""
        video, pasta = self.video_atual, self.pasta_da_aula()
        registro, retomar = lote.Manifesto(pasta), self.painel_saida.retomar.get()
        fatias = [(None, 0)] * len(lista)
        if continuar_playlist:  # cada corte pega o pedaço seguinte da playlist
            try:
                fatias = trilha.fatias_por_corte(opcoes["musica"], self.duracoes_de_saida(lista, vinhetas),
                                                 opcoes.get("inicio_musica", 0))
            except RuntimeError as erro:
                self.terminar("Erro na playlist de músicas", erro=True)
                self.na_tela(avisos.avisar, self.raiz, str(erro).split("\n")[0], "erro", detalhes=str(erro))
                return
        tarefas, usados = [], set()
        for (inicio, fim, nome), (musicas, comeco) in zip(lista, fatias):
            nome = nome or f"corte {formatar_tempo(inicio)} a {formatar_tempo(fim)}"
            final, n = nome, 2  # dois cortes com o mesmo nome na lista: numera o segundo
            while final.lower() in usados:
                final, n = f"{nome} ({n})", n + 1
            usados.add(final.lower())
            do_corte = {**opcoes, "musica": musicas, "inicio_musica": comeco} if musicas else opcoes
            tarefas.append({"inicio": inicio, "fim": fim, "nome": final, "caminho": os.path.join(pasta, final + ".mp4"),
                            "opcoes": do_corte, "assinatura": lote.assinatura(video, inicio, fim, do_corte, vinhetas)})

        def trabalhar(i, t, ao_fracao):
            if retomar and registro.pronto(t["caminho"], t["assinatura"]):
                return False  # já foi gerado com estas mesmas opções
            registro.iniciar(t["caminho"])
            iniciar = lambda p: self.registrar_processo(i, p)
            if vinhetas:
                gerar = lambda **extra: juncao.juntar_cortes(
                    [(video, t["inicio"], t["fim"])], t["caminho"], TRANSICAO_NO_CORTE, ao_iniciar=iniciar,
                    abertura=vinhetas["abertura"], encerramento=vinhetas["encerramento"],
                    duracao_imagem=vinhetas["duracao_imagem"], ao_progresso=ao_fracao, **{**t["opcoes"], **extra})
            else:
                gerar = lambda **extra: cortes.gerar_corte(
                    video, t["inicio"], t["fim"], t["caminho"], ao_iniciar=iniciar, ao_progresso=ao_fracao,
                    **{**t["opcoes"], **extra})
            try:
                self.com_plano_b(gerar, opcoes["usar_gpu"])
            except Exception:
                if self.cancelado.is_set():  # corte pela metade: não deixa arquivo quebrado na pasta
                    try:
                        os.remove(t["caminho"])
                    except OSError:
                        pass
                raise
            registro.concluir(t["caminho"], t["assinatura"])
            self.na_tela(avisos.avisar, self.raiz, f"{t['nome']} pronto ✓", "sucesso", segundos=2.5)
            return True

        def andamento(prontos, total, geral, rodando):
            self.mostrar_andamento(f"Cortes: {prontos} de {total} prontos ({rodando} em andamento) — "
                                   f"{geral * 100:.0f}%", geral)

        gerados, pulados, erros = lote.executar(
            tarefas, trabalhar, self.painel_saida.paralelos(), andamento, self.cancelado)
        if self.cancelado.is_set():
            self.terminar(f"Cancelado — {gerados + pulados} de {len(tarefas)} prontos. Gere de novo para continuar de onde parou.")
            self.na_tela(avisos.avisar, self.raiz, f"Cancelado: {gerados + pulados} de {len(tarefas)} cortes prontos. "
                         "Clique em Gerar de novo para continuar.", "info", segundos=8)
            return
        local = "Cortes" + os.sep + os.path.basename(pasta)
        if erros:
            i, erro = erros[0]
            self.terminar(f"Erro no corte \"{tarefas[i]['nome']}\" — {gerados + pulados} pronto(s). "
                          "Gere de novo para continuar de onde parou.", erro=True)
            self.na_tela(avisos.avisar, self.raiz, f"Erro no corte \"{tarefas[i]['nome']}\" ({gerados + pulados} "
                         "pronto(s)). Clique em Gerar de novo para continuar.", "erro", detalhes=str(erro))
            return
        extra = f" ({pulados} já estavam prontos)" if pulados else ""
        self.terminar(f"✓ {gerados + pulados} corte(s) em {local}{extra}")
        self.na_tela(avisos.avisar, self.raiz, f"{gerados} corte(s) gerado(s){extra}", "sucesso", segundos=6)
        self.na_tela(abrir_pasta, pasta)
