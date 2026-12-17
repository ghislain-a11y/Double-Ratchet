class Paquet:

    def __init__(self, emetteur, message_chiffre, nonce, cle_publique_dh=None, numero_message=0, numero_precedent=0):

        self.emetteur = emetteur
        self.message_chiffre = message_chiffre
        self.nonce = nonce                                   #nonce permettant de chiffrer et déchiffrer par AES-GCM
        self.cle_publique_dh = cle_publique_dh               #sert à vérifier si on est toujours dans la même session de diffie
        self.numero_message = numero_message                 #numero du message dans la chaîne actuelle
        self.numero_precedent = numero_precedent             #nombre de message dans la chaîne précédent
        
        """
		- AES : Algorithme de chiffrement symétrique qui utilise une même clé secrète pour chiffrer et déchiffrer
		Confidentialité : une personne qui ne possède pas la clé ne peut pas lire le message
		- GCM : mode de fonctionnement qui ajoute une protection permettant de vérifier que le message n'a pas été modifié.
		Authenticité et intégrité : le destinataire peut vérifier que le message n'a pas été modifié et que son authentification est valide
		"""
