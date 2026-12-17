from diffie_hellman.cle_privee import ClePrivee
from protocole.paquet import Paquet
from protocole.doubleRatchet import Ratchet
from protocole.chiffrement import Chiffrement

class Personne:
    
    def __init__(self, nom, p ,g):
        
        self.nom = nom
        self.p = p
        self.g = g
        # Génération de la clé privée
        self.cle_privee = self.generer_cle_privee()
        
        # Mise en place de ratchet personnel
        self.ratchet = Ratchet()
        self.chiffrement = Chiffrement()
        
        # Transmission des clés DH au ratchet
        self.ratchet.clePriv = self.cle_privee
        self.ratchet.clePu = self.cle_publique()
        
        # Boîte de réception personnelle
        self.boite_reception = []
        

    def generer_cle_privee(self):
        iCle = ClePrivee(self.p, self.g)
        cle = iCle.generer_cle_privee()
        return cle
        
    def cle_publique(self):
        cle_publique = pow(self.g, self.cle_privee, self.p)
        return cle_publique


    def cle_secrete_partage(self, cle_publique_autre):
		
        commun = pow(cle_publique_autre, self.cle_privee, self.p)
        
        return commun
        
    def envoyer_message(self, destinataire, message):
        if self.ratchet.Cks is None:
            self.ratchet.changer_cle_publique(self.p, self.g)

        cle_message, num_message = self.ratchet.preparer_envoi()
        message_chiffre, nonce = self.chiffrement.chiffrer(message, cle_message)

        paquet = Paquet(
            self.nom,
            message_chiffre,
            nonce,
            self.ratchet.clePu,
            num_message,
            self.ratchet.Np
        )

        destinataire.boite_reception.append(paquet)
        return paquet
    
        
   
   
    def recevoir_message(self):
        
        if not self.boite_reception:
            print("Aucun nouveau message pour", self.nom)
            return None

        # Récupération du premier paquet
        paquet = self.boite_reception.pop(0)
        
        ratchet = self.ratchet
        cle_dh = paquet.cle_publique_dh
        num = paquet.numero_message
        
        # Cas1 : message déjà sauvegardé
        ide = (cle_dh, num)
        if ide in ratchet.cles_sautees:
            cle_message = ratchet.cles_sautees.pop(ide)
        else:
            # Cas2: message non sauvegardé et clePublique changé:
            if cle_dh != ratchet.Dha:
                # sauvegarder les clés de l'ancienne chaine
                ratchet.sauvegarder_cles_sautees(paquet.numero_precedent, ratchet.Dha)
                # mettre à jour mes clés de chaine
                ratchet.msj_cle_chaine(cle_dh, self.p, self.g)
            # sauvegarder les clés manquantes si non
            if num < ratchet.Nr:
                raise ValueError("Message déjà traité ou clé indisponible")
            ratchet.sauvegarder_cles_sautees(num, cle_dh)
            
            # récupérer la cle_message du message reçu
            cle_message, num_local = ratchet.preparer_reception()
            if num_local != num:
                raise ValueError("Numéro de message incohérent")
        # déchiffrer le message
        message = self.chiffrement.dechiffrer(paquet.message_chiffre, cle_message, paquet.nonce)

        return paquet.emetteur, message

    

