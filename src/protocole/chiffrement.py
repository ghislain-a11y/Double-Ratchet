import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class Chiffrement:

    def chiffrer(self, message, cle_message):
        # Conversion du message en octets
        message = message.encode("utf-8")

        # Création de l'objet AES-GCM
        aesgcm = AESGCM(cle_message)

        # Génération d'un nonce aléatoire de 12 octets
        nonce = os.urandom(12)

        # Chiffrement du message
        message_chiffre = aesgcm.encrypt(nonce, message, None)

        return message_chiffre, nonce

    
    def dechiffrer(self, message_chiffre, cle_message, nonce):
        # Création de l'objet AES-GCM
        aesgcm = AESGCM(cle_message)

        # Déchiffrement et vérification de l'authenticité
        message_clair = aesgcm.decrypt(nonce, message_chiffre, None)

        return message_clair.decode("utf-8")

