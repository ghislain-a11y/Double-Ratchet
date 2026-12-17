"""Tests fonctionnels du démonstrateur Double Ratchet (paramètres pédagogiques)."""
from copy import deepcopy
import unittest

from cryptography.exceptions import InvalidTag
from protocole.personne import Personne

P, G = 281, 148


def creer_pair():
    alice = Personne("Alice", P, G)
    bob = Personne("Bob", P, G)
    secret_a = alice.cle_secrete_partage(bob.cle_publique())
    secret_b = bob.cle_secrete_partage(alice.cle_publique())
    if secret_a != secret_b:
        raise AssertionError("Les secrets DH initiaux diffèrent.")
    alice.ratchet.initialiser_role(secret_a, P, "initiateur")
    bob.ratchet.initialiser_role(secret_b, P, "repondeur")
    alice.ratchet.Dha = bob.cle_publique()
    bob.ratchet.Dha = alice.cle_publique()
    return alice, bob


class TestDoubleRatchet(unittest.TestCase):
    def test_conversation_bidirectionnelle(self):
        alice, bob = creer_pair()
        paquet = alice.envoyer_message(bob, "Bonjour Bob")
        self.assertIsNotNone(paquet)
        self.assertEqual(bob.recevoir_message(), ("Alice", "Bonjour Bob"))
        alice.envoyer_message(bob, "Deuxième message")
        self.assertEqual(bob.recevoir_message(), ("Alice", "Deuxième message"))
        bob.envoyer_message(alice, "Bonjour Alice")
        self.assertEqual(alice.recevoir_message(), ("Bob", "Bonjour Alice"))

    def test_forward_secrecy_anciens_messages(self):
        alice, bob = creer_pair()
        anciens = []
        for texte in ("ancien 1", "ancien 2", "ancien 3"):
            paquet = alice.envoyer_message(bob, texte)
            anciens.append(deepcopy(paquet))
            self.assertEqual(bob.recevoir_message(), ("Alice", texte))

        # L'état courant de Bob ne doit pas permettre de remonter la chaîne
        # pour retrouver les clés de messages déjà consommées.
        for paquet in anciens:
            copie = deepcopy(bob)
            copie.boite_reception = [deepcopy(paquet)]
            with self.assertRaises((InvalidTag, ValueError, TypeError)):
                copie.recevoir_message()

    def test_post_compromise_recovery(self):
        alice, bob = creer_pair()
        # Un aller-retour initialise les deux chaînes et fait avancer le ratchet.
        bob.envoyer_message(alice, "initialisation Bob")
        alice.recevoir_message()
        alice.envoyer_message(bob, "initialisation Alice")
        bob.recevoir_message()
        mallory = deepcopy(bob)
        mallory.nom = "Mallory"

        # Après compromission, Mallory peut lire le prochain message de Bob.
        paquet_bob = bob.envoyer_message(alice, "message compromis")
        cle, _ = mallory.ratchet.preparer_envoi()
        self.assertEqual(
            mallory.chiffrement.dechiffrer(
                paquet_bob.message_chiffre, cle, paquet_bob.nonce
            ),
            "message compromis",
        )
        self.assertEqual(alice.recevoir_message(), ("Bob", "message compromis"))

        # Alice répond avec sa nouvelle clé DH. Mallory peut tenter de suivre,
        # mais on effectue cette tentative sur une copie jetable de son état.
        paquet_alice = alice.envoyer_message(bob, "réponse après DH")
        mallory_tentative = deepcopy(mallory)
        mallory_tentative.boite_reception = [deepcopy(paquet_alice)]
        # La lecture peut réussir ici : la clé privée de Bob compromise permet
        # encore de traiter cette étape. Cela ne doit pas modifier l'état témoin.
        mallory_tentative.recevoir_message()
        self.assertEqual(bob.recevoir_message(), ("Alice", "réponse après DH"))

        # Bob a généré une nouvelle paire DH à la réception de la réponse.
        # Mallory, restée sur son ancien état, ne peut pas lire le message suivant.
        paquet_retabli = bob.envoyer_message(alice, "message après récupération")
        cle_mallory, _ = mallory.ratchet.preparer_envoi()
        with self.assertRaises(InvalidTag):
            mallory.chiffrement.dechiffrer(
                paquet_retabli.message_chiffre, cle_mallory, paquet_retabli.nonce
            )
        self.assertEqual(
            alice.recevoir_message(), ("Bob", "message après récupération")
        )


if __name__ == "__main__":
    unittest.main()
