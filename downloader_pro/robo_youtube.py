"""Robô que posta vídeos no YouTube Studio, num Chrome de verdade (perfil próprio do programa, login feito uma vez).

Tudo roda na mesma thread (o Playwright não pode ser usado de outra). Cada passo espera a tela do Studio
responder, como uma pessoa faria; se o YouTube mudar o visual, o erro diz em que passo parou.
"""
import os
import re
import time

from .config import PASTA_SCRIPT

PASTA_PERFIL = os.path.join(PASTA_SCRIPT, "Perfil do YouTube")  # login do Google fica aqui, nunca vai pro GitHub
ESTUDIO = "https://studio.youtube.com"
BOTAO_CRIAR = "button[aria-label='Criar'], button[aria-label='Create']"  # confirmado no Studio em pt-BR
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


class ErroPostagem(RuntimeError):
    pass


class LimiteDeEnvios(ErroPostagem):
    """O YouTube recusou novos envios por hoje ("O limite diário de envios foi alcançado")"""


class NavegadorFechado(ErroPostagem):
    """A janela do Chrome do robô foi fechada (ou o Chrome caiu) no meio da postagem"""


class Cancelado(Exception):
    pass


def disponivel():
    """True se o Playwright (que controla o Chrome) está instalado"""
    try:
        import playwright.sync_api  # noqa: F401
        return True
    except ImportError:
        return False


class RoboYoutube:
    def __init__(self, ao_status=None, cancelado=None):
        """ao_status(texto): relata o passo atual; cancelado: threading.Event que interrompe a postagem"""
        self.ao_status = ao_status or (lambda texto: None)
        self.cancelado = cancelado
        self.playwright = self.contexto = self.pagina = None

    # --- Abrir e fechar ---
    def abrir(self):
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        os.makedirs(PASTA_PERFIL, exist_ok=True)
        try:
            self.contexto = self.playwright.chromium.launch_persistent_context(
                PASTA_PERFIL, channel="chrome", headless=False, viewport=None, locale="pt-BR",
                args=["--disable-blink-features=AutomationControlled", "--start-maximized"],
                ignore_default_args=["--enable-automation"])
        except Exception as erro:
            self.fechar()
            raise ErroPostagem("Não consegui abrir o Google Chrome. Ele está instalado? Se este mesmo robô já está "
                               f"aberto em outra janela, feche-o.\n{erro}")
        self.pagina = self.contexto.pages[0] if self.contexto.pages else self.contexto.new_page()
        self.pagina.set_default_timeout(30000)

    def fechar(self):
        for objeto, metodo in ((self.contexto, "close"), (self.playwright, "stop")):
            try:
                if objeto:
                    getattr(objeto, metodo)()
            except Exception:
                pass
        self.contexto = self.playwright = self.pagina = None

    def verificar_cancelado(self):
        if self.cancelado is not None and self.cancelado.is_set():
            raise Cancelado()

    def checar_navegador(self, erro=None):
        """Levanta NavegadorFechado se o Chrome do robô não existe mais"""
        fechado = "has been closed" in str(erro or "") or "closed" in str(erro or "").lower() and "target" in str(erro or "").lower()
        try:
            fechado = fechado or self.pagina is None or self.pagina.is_closed()
        except Exception:
            fechado = True
        if fechado:
            raise NavegadorFechado("A janela do Chrome do robô foi fechada no meio da postagem.")

    def verificar_limite(self):
        """O Studio avisa na própria janela de envio quando a conta atingiu o limite de vídeos por dia"""
        try:
            if self.pagina.get_by_text(re.compile(r"limite di.rio de envios", re.I)).count():
                raise LimiteDeEnvios("O YouTube atingiu o limite diário de envios desta conta (\"Você poderá fazer o "
                                     "upload de mais vídeos em 24 horas\"). Tente de novo mais tarde. Nada foi "
                                     "perdido: os vídeos que faltam continuam na pasta.")
        except LimiteDeEnvios:
            raise
        except Exception:
            pass

    def esperar(self, condicao, limite, descricao):
        """Espera 'condicao()' ficar verdadeira (checando o cancelamento); ErroPostagem se estourar o tempo"""
        fim = time.time() + limite
        while time.time() < fim:
            self.verificar_cancelado()
            self.verificar_limite()
            try:
                if condicao():
                    return
            except Exception as erro:
                self.checar_navegador(erro)  # janela fechada: não adianta esperar mais
            time.sleep(0.5)
        raise ErroPostagem(f"Demorou demais: {descricao}")

    # --- Login ---
    def entrar_no_estudio(self, limite_login=300):
        """Abre o Studio. Se a conta não estiver logada, espera a pessoa entrar na janela do Chrome."""
        self.ao_status("Abrindo o YouTube Studio…")
        self.pagina.goto(ESTUDIO)
        avisou = []

        def pronto():
            url = self.pagina.url
            if "studio.youtube.com" in url and self.pagina.locator(BOTAO_CRIAR).count():
                return True
            if "studio.youtube.com" not in url and not avisou:
                avisou.append(1)
                self.ao_status("Faça login no Google na janela do Chrome que abriu (só na primeira vez)…")
            return False
        self.esperar(pronto, limite_login, "o login no YouTube (a janela do Chrome continua aberta para você entrar)")

    # --- Postar um vídeo ---
    def postar(self, arquivo, titulo, quando=None, descricao=""):
        """Envia 'arquivo' com 'titulo' (veja _postar). Se falhar, guarda uma foto da tela e o erro para diagnóstico."""
        try:
            self._postar(arquivo, titulo, quando, descricao)
        except Cancelado:
            raise
        except Exception as erro:
            try:
                self.checar_navegador(erro)
            except NavegadorFechado as fechado:
                raise fechado from erro
            except Exception:
                pass
            self.guardar_diagnostico(arquivo, erro)
            raise

    def guardar_diagnostico(self, arquivo, erro):
        """Salva 'Diagnóstico da postagem.png' (como estava a tela do Chrome) e '.txt' (erro e textos visíveis)"""
        base = os.path.join(PASTA_SCRIPT, "Diagnóstico da postagem")
        try:
            self.pagina.screenshot(path=base + ".png")
        except Exception:
            pass
        try:
            visivel = self.pagina.locator("ytcp-uploads-dialog, #dialog").first.inner_text(timeout=3000)
        except Exception:
            visivel = "(não consegui ler a janela)"
        try:
            with open(base + ".txt", "w", encoding="utf-8") as f:
                f.write(f"Vídeo: {arquivo}\nErro: {type(erro).__name__}: {erro}\n\nTexto na janela de envio:\n{visivel}\n")
        except OSError:
            pass

    def _postar(self, arquivo, titulo, quando=None, descricao=""):
        """Envia 'arquivo' com 'titulo'. 'quando' (datetime) agenda a publicação; sem ele, publica agora.
        Só retorna depois de o Studio confirmar. Levanta ErroPostagem/Cancelado."""
        p = self.pagina
        titulo = titulo.strip()[:100]
        self.ao_status("Abrindo a janela de envio…")
        p.goto(ESTUDIO)
        self.esperar(lambda: p.locator(BOTAO_CRIAR).count() > 0, 60, "o botão Criar do Studio")
        p.locator(BOTAO_CRIAR).first.click()
        self.clicar_primeiro(["#text-item-0", "tp-yt-paper-item:has-text('Enviar vídeos')", "text=Enviar vídeos"],
                             "o item 'Enviar vídeos' do menu Criar")

        self.ao_status("Enviando o arquivo…")
        self.esperar(lambda: p.locator("input[type=file]").count() > 0, 30, "o seletor de arquivo")
        p.locator("input[type=file]").first.set_input_files(arquivo)
        self.esperar(lambda: p.locator("#title-textarea #textbox").count() > 0, 120, "a tela de detalhes do vídeo")

        self.ao_status("Preenchendo o título…")
        caixa = p.locator("#title-textarea #textbox").first
        caixa.click()
        p.keyboard.press("Control+A")
        p.keyboard.insert_text(titulo)
        if descricao.strip():
            desc = p.locator("#description-textarea #textbox").first
            desc.click()
            p.keyboard.press("Control+A")
            p.keyboard.insert_text(descricao.strip())

        self.esperar(lambda: p.locator("[name=VIDEO_MADE_FOR_KIDS_NOT_MFK]").count() > 0, 30,
                     "a pergunta 'é conteúdo para crianças'")
        p.locator("[name=VIDEO_MADE_FOR_KIDS_NOT_MFK]").first.click()

        for passo in ("Elementos do vídeo", "Verificações", "Visibilidade"):
            self.verificar_cancelado()
            self.ao_status(f"Avançando: {passo}…")
            self.esperar(lambda: p.locator("#next-button:not([disabled])").count() > 0, 60, f"o botão Avançar ({passo})")
            p.locator("#next-button").first.click()
            time.sleep(0.8)

        if quando:
            self.ao_status(f"Agendando para {quando:%d/%m/%Y às %H:%M}…")
            self.agendar(quando)
        else:
            self.ao_status("Publicando…")
            self.clicar_primeiro(["[name=PUBLIC]", "tp-yt-paper-radio-button:has-text('Público')"], "a opção Público")

        self.ao_status("Esperando o envio terminar…")
        for tentativa in range(4):
            # espera o envio E a verificação de direitos terminarem; clicar antes só faz o Studio mostrar um aviso
            self.esperar(lambda: self.envio_terminou(), 1800, "o envio e a verificação do vídeo terminarem")
            p.locator("#done-button").first.click()
            try:
                self.esperar(lambda: self.fechar_aviso_de_verificacao() or self.confirmou(), 45,
                             "a confirmação do YouTube")
                break
            except ErroPostagem:
                if tentativa == 3:
                    raise
                self.ao_status("O YouTube ainda está verificando o vídeo, esperando para publicar de novo…")
        self.clicar_primeiro(["#close-button", "ytcp-button#close-button", "button:has-text('Fechar')"],
                             "o botão Fechar da confirmação", obrigatorio=False)

    def clicar_primeiro(self, seletores, descricao, obrigatorio=True):
        """Clica no primeiro seletor que existir na tela"""
        fim = time.time() + 20
        while time.time() < fim:
            for seletor in seletores:
                alvo = self.pagina.locator(seletor)
                if alvo.count():
                    alvo.first.click()
                    return True
            time.sleep(0.4)
        if obrigatorio:
            raise ErroPostagem(f"Não achei {descricao}. O YouTube pode ter mudado a tela.")
        return False

    def agendar(self, quando):
        p = self.pagina
        self.clicar_primeiro(["#second-container-expand-button", "ytcp-icon-button#second-container-expand-button",
                              "text=Programar"], "a opção Programar")
        self.clicar_primeiro(["#datepicker-trigger", "ytcp-datetime-picker #datepicker-trigger"], "o campo de data")
        campo_data = p.locator("input[aria-label='Inserir data']").first  # confirmado no Studio em pt-BR
        self.esperar(lambda: campo_data.is_visible(), 15, "o campo de data")
        campo_data.click()
        p.keyboard.press("Control+A")
        p.keyboard.type(f"{quando.day} de {MESES[quando.month - 1]}. de {quando.year}")
        p.keyboard.press("Enter")
        time.sleep(0.6)
        campo_hora = self.campo_de_hora()
        campo_hora.click()
        p.keyboard.press("Control+A")
        p.keyboard.type(f"{quando:%H:%M}")
        p.keyboard.press("Enter")
        time.sleep(0.6)

    def campo_de_hora(self):
        """O campo de hora é o único campo do seletor de data/hora cujo valor parece 'HH:MM'"""
        campos = self.pagina.locator("ytcp-datetime-picker input")
        for i in range(campos.count()):
            if re.fullmatch(r"\d{1,2}:\d{2}", campos.nth(i).input_value().strip()):
                return campos.nth(i)
        raise ErroPostagem("Não achei o campo de horário do agendamento. O YouTube pode ter mudado a tela.")

    def envio_terminou(self):
        """O botão de concluir só habilita depois de o arquivo subir (o texto muda para 'verificações concluídas')"""
        p = self.pagina
        if p.locator("#done-button[aria-disabled=true], #done-button[disabled]").count():
            return False
        texto = p.locator("ytcp-video-upload-progress").first.inner_text().lower() if p.locator(
            "ytcp-video-upload-progress").count() else ""
        return not re.search(r"enviando|processando.*(\d+)%|carregando|verifica\w*\D{0,12}\d+\s*%", texto) or "concluíd" in texto

    def fechar_aviso_de_verificacao(self):
        """Se o vídeo ainda está sendo verificado, o Studio abre 'Ainda estamos verificando seu conteúdo' com um
        botão Ok antes de agendar. Clica no Ok (o agendamento continua normalmente). Retorna False sempre."""
        p = self.pagina
        try:
            if p.get_by_text(re.compile(r"Ainda estamos verificando", re.I)).count():
                p.get_by_role("button", name=re.compile(r"^\s*ok\s*$", re.I)).first.click(timeout=3000)
                time.sleep(1)
        except Exception:
            pass
        return False

    def confirmou(self):
        """Depois de Concluir o Studio mostra a caixa 'Vídeo programado/publicado'"""
        p = self.pagina
        return p.locator("ytcp-video-share-dialog, #dialog:has-text('programado'), #dialog:has-text('publicado'), "
                         "ytcp-uploads-still-processing-dialog").count() > 0 or p.locator("#done-button").count() == 0
