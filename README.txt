DEMONSTRATEUR DOUBLE RATCHET
============================

Projet pédagogique Python : échange chiffré entre Alice et Bob, observation
par Mallory, démonstrations de Forward Secrecy et de Post-Compromise Security.

1. ARBORESCENCE
---------------

- diffie_hellman/cle_privee.py : génération des clés privées DH.
- kdf/derivation.py           : dérivation des clés de chaîne et de racine.
- protocole/                  : Personne, Ratchet, Paquet et chiffrement AES-GCM.
- interface/fenetre.py        : interface graphique Tkinter.
- main/                       : scripts de démonstration et anciens essais.
- tests/test_protocole.py     : tests fonctionnels automatisés.

2. INSTALLATION
---------------

Python 3.10 ou plus récent est recommandé.

Les commandes suivantes sont à exécuter depuis le dossier double_ratchet/src.

Créer et activer un environnement virtuel (Linux/macOS) :

    python -m venv .venv
    source .venv/bin/activate

Sous Windows PowerShell :

    python3 -m venv .venv
    .venv\Scripts\Activate.ps1

Installer la dépendance :

    python3 -m pip install -r requirements.txt

Tkinter doit également être disponible. Sous Debian/Ubuntu, si nécessaire :

    sudo apt install python3-tk

3. LANCER L'INTERFACE
---------------------

Depuis le dossier racine src :

    python3 -m interface.fenetre

La conversation démarre vide. Choisir Alice ou Bob, saisir un message puis
appuyer sur Entrée ou sur le bouton d'envoi.

4. UTILISER LES MODES DE SECURITE
---------------------------------

CONVERSATION
La conversation normale entre Alice et Bob. Le passage vers une autre vue ne
réinitialise pas la session : les messages et l'état du protocole sont conservés.

FORWARD SECRECY (PRE-COMPROMISSION)
Ce mode ne copie pas l'état de Bob chez Mallory. Il vérifie que les anciens
messages conservés dans l'historique ne peuvent pas être retrouvés à partir de
l'état courant des participants. Les nouveaux messages continuent à être
échangés normalement ; Mallory ne possède pas de copie compromise.

POST-COMPROMISE
L'entrée dans ce mode réalise une copie de l'état cryptographique courant de
Bob chez Mallory. Alice est sélectionnée comme émettrice afin que le premier
message permette d'observer l'accès de Mallory à la chaîne de réception de Bob.
Mallory tente ensuite de lire les messages accessibles avec cette copie.

RENOUVELER LES CLES
Cette action effectue un aller-retour de renouvellement Diffie-Hellman entre
Bob et Alice. Les paquets techniques sont traités par le protocole mais ne
sont pas affichés comme des messages de conversation. Mallory conserve son
ancienne copie de l'état de Bob. Après le renouvellement, Bob est sélectionné
comme émetteur : son nouveau message permet de vérifier que Mallory ne connaît
plus la nouvelle chaîne d'envoi.

REINITIALISER
La réinitialisation recrée Alice et Bob, efface l'historique et l'état de
Mallory, vide la conversation et revient automatiquement à la vue Conversation.

À PROPOS
Ouvre une fenêtre d'information sans changer le mode de simulation en cours.

5. LANCER LES TESTS
-------------------

Depuis le dossier racine :

    python3 -m unittest discover -s tests -v

Les scripts de démonstration historiques peuvent être lancés ainsi :

    python3 -m main.Main_communication
    python3 -m main.Main_pre_compromise
    python3 -m main.Main_post_compromise

6. LIMITE DE SECURITE
---------------------

Les paramètres P = 281 et G = 148 sont volontairement minuscules et servent
uniquement à illustrer le fonctionnement du protocole. Ce projet n'est pas un
système de messagerie sécurisé.
