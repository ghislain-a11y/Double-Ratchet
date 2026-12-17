from __future__ import annotations

from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox
from cryptography.exceptions import InvalidTag

# Le fichier est placé dans src/interface/ : on ajoute src au chemin Python.
PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from protocole.personne import Personne
from protocole.chiffrement import Chiffrement


P, G = 281, 148

BG = "#0e0f19"
SIDEBAR = "#171827"
PANEL = "#191a2a"
PANEL_ALT = "#202137"
CHAT_BG = "#10111d"
BORDER = "#303249"
TEXT = "#f3f1ff"
MUTED = "#a7a8c0"
PURPLE = "#a66bea"
PURPLE_DARK = "#6336a0"
BLUE = "#438de8"
BLUE_DARK = "#2459a8"
RED = "#f06b7d"
GREEN = "#55dda0"


class InterfaceDemo:
    """Interface graphique du démonstrateur Double Ratchet."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Double Ratchet — Démonstrateur pédagogique")
        self.root.geometry("1280x900")
        self.root.minsize(1080, 700)
        self.root.configure(bg=BG)

        self.mallory_personne = None
        self.mallory_chiffrement = Chiffrement()
        self.compromis = False
        self.numero_message = 0
        self.historique_paquets = []
        self.mode_actuel = "Conversation"

        self.creer_personnes()
        self.creer_interface()
        self.actualiser_etats()
        self.root.bind("<Configure>", self._adapter_wrap)

    # ------------------------------------------------------------------
    # Initialisation du modèle : les classes du projet restent utilisées.
    # ------------------------------------------------------------------
    def creer_personnes(self):
        self.alice = Personne("Alice", P, G)
        self.bob = Personne("Bob", P, G)

        secret_alice = self.alice.cle_secrete_partage(self.bob.cle_publique())
        secret_bob = self.bob.cle_secrete_partage(self.alice.cle_publique())
        if secret_alice != secret_bob:
            raise ValueError("Échec de l'initialisation Diffie-Hellman.")

        self.alice.ratchet.initialiser_role(secret_alice, P, "initiateur")
        self.bob.ratchet.initialiser_role(secret_bob, P, "repondeur")
        self.alice.ratchet.Dha = self.bob.cle_publique()
        self.bob.ratchet.Dha = self.alice.cle_publique()

    # ------------------------------------------------------------------
    # Construction de l'interface.
    # ------------------------------------------------------------------
    def creer_interface(self):
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        self.creer_entete()
        self.creer_sidebar()

        zone = tk.Frame(self.root, bg=BG, padx=18, pady=16)
        zone.grid(row=1, column=1, sticky="nsew")
        zone.grid_columnconfigure(0, weight=7, uniform="haut")
        zone.grid_columnconfigure(1, weight=3, uniform="haut")
        zone.grid_rowconfigure(0, weight=6)
        zone.grid_rowconfigure(1, weight=3)

        self.creer_conversation(zone)
        self.creer_mallory(zone)
        self.creer_panneaux_bas(zone)

    def creer_entete(self):
        header = tk.Frame(self.root, bg="#1a1b2b", height=78, padx=30)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)

        tk.Label(
            header, text="🔒", bg="#1a1b2b", fg=PURPLE,
            font=("Segoe UI", 25, "bold")
        ).pack(side="left", pady=12)

        tk.Label(
            header, text="Double Ratchet", bg="#1a1b2b", fg=TEXT,
            font=("Segoe UI", 21, "bold")
        ).pack(side="left", padx=(14, 7))

        tk.Label(
            header, text="— Démonstrateur pédagogique",
            bg="#1a1b2b", fg="#b99af4",
            font=("Segoe UI", 19, "bold")
        ).pack(side="left")

    def creer_sidebar(self):
        side = tk.Frame(self.root, bg=SIDEBAR, width=248, padx=12, pady=24)
        side.grid(row=1, column=0, sticky="ns")
        side.grid_propagate(False)

        self.nav_buttons = {}
        items = [
            ("Conversation", "●", "Conversation"),
            ("Forward Secrecy", "◇", "Forward Secrecy\n(Pré-compromission)"),
            ("Post-Compromise", "↻", "Post-Compromise\n(Sécurité après\ncompromission)"),
            ("À propos", "ⓘ", "À propos"),
        ]

        for key, symbol, label in items:
            button = tk.Button(
                side,
                text=f"{symbol}   {label}",
                command=lambda k=key: self.changer_mode(k),
                anchor="w",
                justify="left",
                bg=PURPLE_DARK if key == "Conversation" else SIDEBAR,
                fg=TEXT if key == "Conversation" else "#d2d0e3",
                activebackground="#34234f",
                activeforeground="white",
                relief="flat",
                bd=0,
                highlightthickness=0,
                padx=14,
                pady=15,
                font=("Segoe UI", 11, "bold" if key == "Conversation" else "normal"),
                cursor="hand2",
            )
            button.pack(fill="x", pady=5)
            self.nav_buttons[key] = button

        tk.Frame(side, bg="#292941", height=1).pack(fill="x", pady=(18, 14))
        tk.Label(
            side, text="ACTIONS", bg=SIDEBAR, fg="#777b9c",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=12)
        self.renew_button = tk.Button(
            side,
            text="↻   Renouveler les clés",
            command=self.renouveler_cles,
            anchor="w",
            bg="#263c52", fg="#c9e2ff",
            activebackground="#315474", activeforeground="white",
            relief="flat", bd=0, padx=14, pady=12,
            font=("Segoe UI", 10, "bold"), cursor="hand2"
        )
        self.renew_button.pack(fill="x", pady=(8, 5))

        tk.Frame(side, bg="#292941", height=1).pack(fill="x", pady=(14, 14))
        tk.Label(
            side, text="SIMULATION", bg=SIDEBAR, fg="#777b9c",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=12)
        tk.Label(
            side, text="Alice  ↔  Bob", bg=SIDEBAR, fg="#d8c8ff",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", padx=12, pady=(8, 3))
        tk.Label(
            side, text="Mallory observe le canal\nsans participer à l'échange.",
            bg=SIDEBAR, fg=MUTED, justify="left",
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=12)

    def creer_conversation(self, parent):
        card = self.carte(parent)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 12), pady=(0, 12))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        top = tk.Frame(card, bg=PANEL_ALT, padx=20, pady=13)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(1, weight=1)

        tk.Label(
            top, text="●  Alice", bg=PANEL_ALT, fg="#d9b8ff",
            font=("Segoe UI", 16, "bold")
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            top, text="⇄", bg=PANEL_ALT, fg="#bba2ff",
            font=("Segoe UI", 23, "bold")
        ).grid(row=0, column=1)
        tk.Label(
            top, text="●  Bob", bg=PANEL_ALT, fg="#9bc5ff",
            font=("Segoe UI", 16, "bold")
        ).grid(row=0, column=2, sticky="e")
        self.status_comm = tk.Label(
            top, text="●  Communication active",
            bg="#292b42", fg="#d8e6ff",
            font=("Segoe UI", 9), padx=12, pady=7
        )
        self.status_comm.grid(row=0, column=3, padx=(24, 0))

        body = tk.Frame(card, bg=CHAT_BG, padx=14, pady=10)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self.chat_canvas = tk.Canvas(body, bg=CHAT_BG, highlightthickness=0, bd=0)
        self.chat_canvas.grid(row=0, column=0, sticky="nsew")
        chat_scroll = tk.Scrollbar(body, orient="vertical", command=self.chat_canvas.yview)
        chat_scroll.grid(row=0, column=1, sticky="ns")
        self.chat_canvas.configure(yscrollcommand=chat_scroll.set)
        self.chat_messages = tk.Frame(self.chat_canvas, bg=CHAT_BG)
        self.chat_window = self.chat_canvas.create_window((0, 0), window=self.chat_messages, anchor="nw")
        self.chat_messages.bind("<Configure>", lambda _e: (
            self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all")),
            self.chat_canvas.yview_moveto(1.0)
        ))
        self.chat_canvas.bind("<Configure>", lambda e: self.chat_canvas.itemconfigure(self.chat_window, width=e.width))

        composer = tk.Frame(card, bg=PANEL_ALT, padx=14, pady=12)
        composer.grid(row=2, column=0, sticky="ew")
        composer.grid_columnconfigure(2, weight=1)

        self.sender = tk.StringVar(value="Alice")
        self.sender_alice = tk.Button(
            composer, text="●  Alice", command=lambda: self.choisir_emetteur("Alice"),
            bg=PURPLE_DARK, fg="white", activebackground="#8050bf",
            relief="flat", bd=0, highlightthickness=0, padx=13, pady=10, font=("Segoe UI", 10, "bold")
        )
        self.sender_alice.grid(row=0, column=0, padx=(0, 5))
        self.sender_bob = tk.Button(
            composer, text="●  Bob", command=lambda: self.choisir_emetteur("Bob"),
            bg="#292b42", fg="#c8c8dc", activebackground=BLUE_DARK,
            relief="flat", bd=0, highlightthickness=0, padx=13, pady=10, font=("Segoe UI", 10, "bold")
        )
        self.sender_bob.grid(row=0, column=1, padx=(0, 5))

        self.entry = tk.Entry(
            composer, bg="#11121e", fg=TEXT, insertbackground="white",
            relief="flat", font=("Segoe UI", 11)
        )
        self.entry.grid(row=0, column=2, sticky="ew", padx=10, ipady=12)
        self.entry.insert(0, "")
        self.entry.bind("<Return>", lambda _event: self.envoyer())

        tk.Button(
            composer, text="➤", command=self.envoyer,
            bg=PURPLE_DARK, fg="white", activebackground="#8050bf",
            relief="flat", font=("Segoe UI", 15, "bold"),
            padx=16, pady=5, cursor="hand2"
        ).grid(row=0, column=3)

    def creer_mallory(self, parent):
        side = self.carte(parent, padx=18, pady=16)
        side.grid(row=0, column=1, sticky="nsew", pady=(0, 12))
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(6, weight=1)

        # Pas d'avatar : le panneau commence directement par le nom.
        tk.Label(
            side, text="Mallory (attaquante)", bg=PANEL, fg=RED,
            font=("Segoe UI", 15, "bold")
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            side,
            text="Intercepte les messages et tente de les déchiffrer.",
            bg=PANEL, fg="#d0cede", justify="left",
            wraplength=245, font=("Segoe UI", 10)
        ).grid(row=1, column=0, sticky="w", pady=(8, 18))

        self.mallory_state = tk.Label(
            side, text="État non compromis",
            bg="#38202b", fg="#ff9aa8",
            padx=12, pady=12, anchor="w",
            font=("Segoe UI", 10, "bold")
        )
        self.mallory_state.grid(row=2, column=0, sticky="ew")

        actions = tk.Frame(side, bg=PANEL)
        actions.grid(row=3, column=0, sticky="ew", pady=(12, 18))
        actions.grid_columnconfigure(0, weight=1)
        actions.grid_columnconfigure(1, weight=1)

        tk.Button(
            actions, text="↻  Réinitialiser",
            command=self.reinitialiser,
            bg="#34354d", fg="white", activebackground="#464866",
            relief="flat", padx=8, pady=11,
            font=("Segoe UI", 9), cursor="hand2"
        ).grid(row=0, column=0, columnspan=2, sticky="ew")

        tk.Frame(side, bg=BORDER, height=1).grid(row=4, column=0, sticky="new", pady=(0, 12))
        tk.Label(
            side, text="Messages interceptés", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 12, "bold")
        ).grid(row=5, column=0, sticky="w", pady=(0, 8))

        log_box = tk.Frame(side, bg=PANEL)
        log_box.grid(row=6, column=0, sticky="nsew")
        log_box.grid_columnconfigure(0, weight=1)
        log_box.grid_rowconfigure(0, weight=1)
        self.mallory_canvas = tk.Canvas(log_box, bg=PANEL, highlightthickness=0)
        self.mallory_canvas.grid(row=0, column=0, sticky="nsew")
        mallory_scroll = tk.Scrollbar(log_box, orient="vertical", command=self.mallory_canvas.yview)
        mallory_scroll.grid(row=0, column=1, sticky="ns")
        self.mallory_canvas.configure(yscrollcommand=mallory_scroll.set)
        self.mallory_log = tk.Frame(self.mallory_canvas, bg=PANEL)
        self.mallory_window = self.mallory_canvas.create_window((0, 0), window=self.mallory_log, anchor="nw")
        self.mallory_log.bind("<Configure>", lambda _e: self.mallory_canvas.configure(scrollregion=self.mallory_canvas.bbox("all")))
        self.mallory_canvas.bind("<Configure>", lambda e: self.mallory_canvas.itemconfigure(self.mallory_window, width=e.width))
        self.mallory_rows = []

    def creer_panneaux_bas(self, parent):
        bottom = tk.Frame(parent, bg=BG)
        bottom.grid(row=1, column=0, columnspan=2, sticky="nsew")
        bottom.grid_columnconfigure(0, weight=6, uniform="bas")
        bottom.grid_columnconfigure(1, weight=4, uniform="bas")
        bottom.grid_rowconfigure(0, weight=1)

        state = self.carte(bottom, padx=18, pady=13)
        state.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        state.grid_columnconfigure(0, weight=1)
        tk.Label(
            state, text="⚙  État du Double Ratchet", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 14, "bold")
        ).grid(row=0, column=0, sticky="w")

        columns = tk.Frame(state, bg=PANEL)
        columns.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        columns.grid_columnconfigure(0, weight=1, uniform="keys")
        columns.grid_columnconfigure(1, weight=1, uniform="keys")
        self.alice_state_card = self.carte(columns, bg="#211b35", padx=14, pady=12)
        self.alice_state_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.bob_state_card = self.carte(columns, bg="#1b263b", padx=14, pady=12)
        self.bob_state_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        self.alice_state_label = tk.Label(
            self.alice_state_card, text="", bg="#211b35", fg="#e1caff",
            justify="left", anchor="nw", font=("Consolas", 10), wraplength=360
        )
        self.alice_state_label.pack(fill="both", expand=True)
        self.bob_state_label = tk.Label(
            self.bob_state_card, text="", bg="#1b263b", fg="#c4dcff",
            justify="left", anchor="nw", font=("Consolas", 10), wraplength=360
        )
        self.bob_state_label.pack(fill="both", expand=True)

        journal = self.carte(bottom, padx=18, pady=13)
        journal.grid(row=0, column=1, sticky="nsew")
        journal.grid_columnconfigure(0, weight=1)
        journal.grid_rowconfigure(1, weight=1)
        tk.Label(
            journal, text="▤  Journal des événements", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 14, "bold")
        ).grid(row=0, column=0, sticky="w")

        log_frame = tk.Frame(journal, bg=PANEL)
        log_frame.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(0, weight=1)
        self.events = tk.Text(
            log_frame, bg=CHAT_BG, fg="#d3d4e5", relief="flat",
            wrap="word", font=("Segoe UI", 9), padx=10, pady=8,
            state="disabled", height=8
        )
        self.events.grid(row=0, column=0, sticky="nsew")
        scroll = tk.Scrollbar(log_frame, command=self.events.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.events.configure(yscrollcommand=scroll.set)
        self.events.tag_configure("purple", foreground="#c69bff")
        self.events.tag_configure("blue", foreground="#83b9ff")
        self.events.tag_configure("red", foreground="#ff929f")
        self.events.tag_configure("green", foreground="#7ce4ae")

    @staticmethod
    def carte(parent, bg=PANEL, padx=0, pady=0):
        return tk.Frame(
            parent, bg=bg, padx=padx, pady=pady,
            highlightthickness=1, highlightbackground=BORDER
        )

    # ------------------------------------------------------------------
    # Affichage et interactions.
    # ------------------------------------------------------------------
    def choisir_emetteur(self, nom):
        self.sender.set(nom)
        if nom == "Alice":
            self.sender_alice.configure(bg=PURPLE_DARK, fg="white")
            self.sender_bob.configure(bg="#292b42", fg="#c8c8dc")
        else:
            self.sender_bob.configure(bg=BLUE_DARK, fg="white")
            self.sender_alice.configure(bg="#292b42", fg="#c8c8dc")

    def vider_interceptions(self):
        for ligne in self.mallory_rows:
            ligne.destroy()
        self.mallory_rows.clear()
        self.mallory_canvas.configure(scrollregion=self.mallory_canvas.bbox("all"))

    def changer_mode(self, mode):
        # « À propos » est une fenêtre d'information, pas un mode de simulation.
        if mode == "À propos":
            messagebox.showinfo(
                "À propos",
                "Démonstrateur pédagogique du protocole Double Ratchet.\n"
                "Les paramètres cryptographiques utilisés sont volontairement "
                "réduits pour les besoins de la simulation."
            )
            return

        self.mode_actuel = mode
        for key, button in self.nav_buttons.items():
            button.configure(
                bg=PURPLE_DARK if key == mode else SIDEBAR,
                fg=TEXT if key == mode else "#d2d0e3",
                font=("Segoe UI", 11, "bold" if key == mode else "normal")
            )

        if mode == "Conversation":
            self.journal("Vue Conversation sélectionnée. La discussion continue.", "purple")
        elif mode == "Forward Secrecy":
            self.vider_interceptions()
            # Dans cette vue, Mallory ne possède pas l'état de Bob.
            self.mallory_personne = None
            self.compromis = False
            self.mallory_state.configure(
                text="État non compromis", bg="#38202b", fg="#ff9aa8"
            )
            self.journal("Section Forward Secrecy (pré-compromission).", "purple")
            self.journal(
                "Mallory ne possède aucune copie des clés de Bob : les messages précédents restent illisibles.",
                "green"
            )
            self.tester_forward_secrecy()
        elif mode == "Post-Compromise":
            self.vider_interceptions()
            # La compromission est intégrée à l'entrée dans la démonstration.
            self.mallory_personne = deepcopy(self.bob)
            self.mallory_personne.nom = "Mallory"
            self.mallory_personne.boite_reception = []
            self.compromis = True
            self.mallory_state.configure(
                text="État compromis : copie de Bob", bg="#4b2635", fg="#ffabb4"
            )
            # Alice utilise la chaîne de réception actuellement détenue par Bob.
            # C'est le sens d'envoi qui rend la compromission immédiatement
            # observable, même si Bob n'a encore jamais envoyé de message.
            self.choisir_emetteur("Alice")
            self.journal("Section Post-Compromise (après compromission).", "purple")
            self.journal(
                "Mallory vient de copier l'état cryptographique actuel de Bob. Elle peut tenter de lire les prochains messages.",
                "red"
            )

    @staticmethod
    def raccourcir(cle):
        if cle is None:
            return "—"
        if isinstance(cle, bytes):
            valeur = cle.hex()
        else:
            valeur = str(cle)
        return valeur[:12] + "…"

    def actualiser_etats(self):
        a = self.alice.ratchet
        b = self.bob.ratchet

        self.alice_state_label.configure(
            text=(
                "●  Alice (émettrice)\n\n"
                f"Rk  : {self.raccourcir(a.Rk)}\n"
                f"Cks : {self.raccourcir(a.Cks)}\n"
                f"Ckr : {self.raccourcir(a.Ckr)}\n\n"
                f"Ne: {a.Ne}  |  Nr: {a.Nr}  |  Np: {a.Np}"
            )
        )
        self.bob_state_label.configure(
            text=(
                "●  Bob (récepteur)\n\n"
                f"Rk  : {self.raccourcir(b.Rk)}\n"
                f"Cks : {self.raccourcir(b.Cks)}\n"
                f"Ckr : {self.raccourcir(b.Ckr)}\n\n"
                f"Ne: {b.Ne}  |  Nr: {b.Nr}  |  Np: {b.Np}"
            )
        )

    def ajouter_message_systeme(self, texte):
        self.ajouter_bulle("Système", texte, "system")

    def ajouter_bulle(self, auteur, texte, type_message):
        ligne = tk.Frame(self.chat_messages, bg=CHAT_BG)
        ligne.pack(fill="x", pady=6)
        if type_message == "alice":
            couleur, ancre, cote, titre = "#503080", "w", "w", "#e5d2ff"
        elif type_message == "bob":
            couleur, ancre, cote, titre = "#2459a8", "e", "e", "#c9e2ff"
        elif type_message == "system":
            couleur, ancre, cote, titre = "#24263a", "center", "center", "#aeb2cb"
        else:
            couleur, ancre, cote, titre = "#1f4a3b", "e", "e", "#a9f0c9"
        bulle = tk.Frame(ligne, bg=couleur, padx=14, pady=9,
                         highlightthickness=1,
                         highlightbackground="#7652a6" if type_message == "alice" else
                         "#477fcb" if type_message == "bob" else couleur)
        bulle.pack(anchor=ancre, padx=8)
        tk.Label(bulle, text=auteur, bg=couleur, fg=titre,
                 font=("Segoe UI", 8, "bold"), anchor=cote).pack(fill="x")
        tk.Label(bulle, text=texte, bg=couleur, fg=TEXT,
                 font=("Segoe UI", 11), justify="left", wraplength=500,
                 anchor=cote).pack(fill="x", pady=(3, 0))
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))
        self.root.after_idle(lambda: self.chat_canvas.yview_moveto(1.0))

    @staticmethod
    def ajouter_texte(widget, texte, tag=None):
        widget.configure(state="normal")
        widget.insert("end", texte, tag)
        widget.see("end")
        widget.configure(state="disabled")

    def journal(self, texte, couleur=None):
        self.ajouter_texte(self.events, texte + "\n", couleur)

    def ajouter_interception(self, numero, lisible, emetteur):
        row = tk.Frame(self.mallory_log, bg="#222337", padx=10, pady=9)
        row.pack(fill="x", pady=3)
        row.grid_columnconfigure(1, weight=1)
        tk.Label(
            row, text="✉", bg="#222337", fg="#c8c8dc",
            font=("Segoe UI", 12)
        ).grid(row=0, column=0, padx=(0, 10))
        tk.Label(
            row, text=f"Msg #{numero}", bg="#222337", fg=TEXT,
            font=("Segoe UI", 9)
        ).grid(row=0, column=1, sticky="w")
        tk.Label(
            row, text=("✓ Lisible" if lisible else "✕ Illisible"),
            bg="#222337", fg=(GREEN if lisible else RED),
            font=("Segoe UI", 9, "bold")
        ).grid(row=0, column=2, sticky="e")
        self.mallory_rows.append(row)
        self.mallory_canvas.configure(scrollregion=self.mallory_canvas.bbox("all"))
        self.mallory_canvas.yview_moveto(1.0)

    def envoyer(self):
        message = self.entry.get().strip()
        if not message:
            return

        nom = self.sender.get()
        emetteur = self.alice if nom == "Alice" else self.bob
        destinataire = self.bob if nom == "Alice" else self.alice
        couleur = "alice" if nom == "Alice" else "bob"

        try:
            paquet = emetteur.envoyer_message(destinataire, message)
            self.numero_message += 1
            numero = self.numero_message
            self.historique_paquets.append((deepcopy(paquet), destinataire.nom))

            lisible = False
            if self.mode_actuel == "Forward Secrecy":
                self.journal(
                    f"Mallory ne possède pas l'état de Bob : le message #{numero} reste illisible.",
                    "green"
                )
            elif self.compromis and self.mallory_personne is not None:
                lisible = self.tentative_mallory(paquet, numero)
            self.ajouter_interception(numero, lisible, nom)

            resultat = destinataire.recevoir_message()
            if resultat is None:
                raise RuntimeError("Le destinataire n'a pas reçu le paquet.")
            auteur_recu, texte_recu = resultat
            self.ajouter_bulle(auteur_recu, f"{texte_recu}   ·   {self.heure()}", couleur)

            self.journal(
                f"{self.heure()}  {nom} chiffre le message #{numero} ; "
                f"{destinataire.nom} le déchiffre.",
                "purple" if nom == "Alice" else "blue"
            )
            self.entry.delete(0, "end")
            self.actualiser_etats()

        except InvalidTag:
            messagebox.showerror("Échec", "Authentification AES-GCM invalide.")
            self.actualiser_etats()
        except (ValueError, TypeError, IndexError, AttributeError, RuntimeError) as erreur:
            messagebox.showerror("Erreur de protocole", str(erreur))
            self.actualiser_etats()
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    @staticmethod
    def heure():
        from datetime import datetime
        return datetime.now().strftime("%H:%M")

    # ------------------------------------------------------------------
    # Mallory : copie réelle de l'état de Bob (chaînes d'envoi et réception).
    # ------------------------------------------------------------------
    def compromettre(self):
        """Copie l'état courant de Bob dans l'espace de Mallory."""
        self.mallory_personne = deepcopy(self.bob)
        self.mallory_personne.nom = "Mallory"
        self.mallory_personne.boite_reception = []
        self.compromis = True
        self.mallory_state.configure(
            text="État compromis : copie du ratchet de Bob",
            bg="#4b2635", fg="#ffabb4"
        )
        self.journal("Mallory copie l'état cryptographique de Bob.", "red")

    def tentative_mallory(self, paquet, numero):
        try:
            if paquet.emetteur == "Alice":
                # Mallory joue le rôle d'un second récepteur possédant la copie de Bob.
                self.mallory_personne.boite_reception.append(deepcopy(paquet))
                resultat = self.mallory_personne.recevoir_message()
                if resultat is None:
                    raise ValueError("Paquet non reçu par la copie de Mallory")
                lisible = True
            else:
                # Pour les messages sortants de Bob, Mallory possède sa chaîne Cks.
                cle_message, _ = self.mallory_personne.ratchet.preparer_envoi()
                self.mallory_chiffrement.dechiffrer(
                    paquet.message_chiffre, cle_message, paquet.nonce
                )
                lisible = True
        except (InvalidTag, ValueError, TypeError, IndexError, AttributeError):
            lisible = False

        if lisible:
            self.journal(f"Mallory lit le message #{numero}.", "red")
        else:
            self.journal(f"Mallory intercepte le message #{numero}, mais ne peut pas le lire.", "green")
        return lisible

    def tester_forward_secrecy(self):
        if not self.historique_paquets:
            self.journal("Forward Secrecy : envoie d'abord au moins un message.", "purple")
            return

        echecs = 0
        lectures = 0
        for paquet, nom_destinataire in self.historique_paquets:
            destinataire = self.bob if nom_destinataire == "Bob" else self.alice
            copie = deepcopy(destinataire)
            copie.boite_reception = [deepcopy(paquet)]
            try:
                resultat = copie.recevoir_message()
                if resultat is not None:
                    lectures += 1
            except (InvalidTag, ValueError, TypeError, IndexError):
                echecs += 1

        if echecs == len(self.historique_paquets) and lectures == 0:
            self.journal(
                "Forward Secrecy : aucun ancien message n'est déchiffrable "
                "avec l'état courant des destinataires.", "green"
            )
        else:
            self.journal(
                f"Forward Secrecy : {lectures} ancien(s) message(s) encore lisible(s) "
                f"sur {len(self.historique_paquets)}.", "red"
            )

    def renouveler_cles(self):
        """Effectue un échange DH de contrôle sans ajouter de bulles au chat."""
        if self.mode_actuel != "Post-Compromise" or not self.compromis:
            self.journal(
                "Le renouvellement est disponible après avoir sélectionné Post-Compromise.",
                "purple"
            )
            return

        try:
            # Les paquets de contrôle transportent les nouvelles clés publiques.
            # Leur contenu est volontairement masqué : ce ne sont pas des messages
            # de conversation, mais des étapes internes du protocole.
            with redirect_stdout(StringIO()):
                self.bob.envoyer_message(self.alice, "[RENOUVELLEMENT_DH]")
                recu_alice = self.alice.recevoir_message()
                if recu_alice != ("Bob", "[RENOUVELLEMENT_DH]"):
                    raise RuntimeError("Alice n'a pas validé le premier échange DH.")

                self.alice.envoyer_message(self.bob, "[REPONSE_DH]")
                recu_bob = self.bob.recevoir_message()
                if recu_bob != ("Alice", "[REPONSE_DH]"):
                    raise RuntimeError("Bob n'a pas validé la réponse DH.")

            # Mallory conserve volontairement sa copie compromise antérieure.
            # Le premier message applicatif après le renouvellement doit partir
            # de Bob pour démontrer la nouvelle chaîne d'envoi de Bob.
            self.choisir_emetteur("Bob")
            self.journal(
                "Renouvellement DH effectué : Alice et Bob ont établi de nouvelles chaînes.",
                "green"
            )
            self.journal(
                "Mallory conserve son ancien état compromis. Envoie maintenant un message depuis Bob pour tester la récupération.",
                "purple"
            )
            self.actualiser_etats()
        except Exception as erreur:
            self.journal(f"Échec du renouvellement DH : {type(erreur).__name__}: {erreur}", "red")
            messagebox.showerror(
                "Échec du renouvellement", f"{type(erreur).__name__}: {erreur}", parent=self.root
            )

    # ------------------------------------------------------------------
    # Réinitialisation.
    # ------------------------------------------------------------------
    def reinitialiser(self):
        if not messagebox.askyesno(
            "Réinitialiser", "Recommencer la simulation depuis le début ?",
            parent=self.root
        ):
            return

        self.mallory_personne = None
        self.compromis = False
        self.numero_message = 0
        self.historique_paquets = []
        self.creer_personnes()

        for widget in self.chat_messages.winfo_children():
            widget.destroy()
        self.events.configure(state="normal")
        self.events.delete("1.0", "end")
        self.events.configure(state="disabled")

        for row in self.mallory_rows:
            row.destroy()
        self.mallory_rows.clear()

        self.mallory_state.configure(
            text="État non compromis", bg="#38202b", fg="#ff9aa8"
        )
        self.entry.delete(0, "end")
        self.choisir_emetteur("Alice")
        # Une nouvelle session repart toujours de la vue Conversation.
        # Cela évite d'afficher Post-Compromise alors que Mallory a été effacée.
        self.changer_mode("Conversation")
        self.journal("Session réinitialisée.")
        self.actualiser_etats()

    def _adapter_wrap(self, event):
        if event.widget is self.root and hasattr(self, "alice_state_label"):
            largeur = max(220, int(event.width * 0.22))
            self.alice_state_label.configure(wraplength=largeur)
            self.bob_state_label.configure(wraplength=largeur)


if __name__ == "__main__":
    root = tk.Tk()
    app = InterfaceDemo(root)
    root.mainloop()
