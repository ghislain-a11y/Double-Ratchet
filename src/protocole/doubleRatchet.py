from kdf.derivation import Derivation
from protocole.chiffrement import Chiffrement
from diffie_hellman.cle_privee import ClePrivee

class Ratchet:
	
	def __init__(self):
		# clés cryptographiques
		self.Rk = None                             # cle_racine initiale
		self.Cks = None                            # clé de chaine d'envoie
		self.Ckr = None                            # clé de chaine de réception
		
		# clés de Diffie_hellman
		self.clePriv = None                        # clePriv de utilisateur locale/ Personne
		self.clePu = None                          # clePubllique de l'utilisateur locale
		self.Dha = None                            # clePublique reçue de l'autre utilisateur/Récepteur selon contexte
		
		# Compteurs
		self.Ne = 0                                # Nombre de msg envoyés dans la chaine actuelle
		self.Nr = 0                                # Nombre de msg reçu dans la chaine actuelle
		self.Np = 0                                # Nombre de msg envoyés dans la chaine précédente
		
		# liste des cles_sautees
		self.cles_sautees = {}


	def initialiser_role(self, secret_dh, p, role):
		# Conversion du secret DH en octet si nécessaire
		if isinstance(secret_dh, int):
			longueur = (p.bit_length() +  7) // 8 # combien d'octet permettent de stocker secret_dh
			secret_dh = secret_dh.to_bytes(longueur, 'big')
		
		# Cle racine initiale commune aux deux personnes
		cle_racine_initiale = b'\x00' * 32
		
		# Dérivation de la nouvelle clé racine et de la première chaine
		derivation = Derivation()
		self.Rk, cle_chaine = derivation.root_kdf(cle_racine_initiale, secret_dh)
		
		# Attribution de la chaine selon le rôle
		if role == "initiateur":
			self.Cks = cle_chaine
		
		elif role == "repondeur":
			self.Ckr = cle_chaine
		
		else:
			raise ValueError("Role incoonnu")
	
	
	def changer_cle_publique(self, p, g):
		# Mémoriser la longueur de la chaîne précédente
		self.Np = self.Ne
		self.Ne = 0

		# Générer une nouvelle paire de clés DH
		generation = ClePrivee(p, g)
		self.clePriv = generation.generer_cle_privee()
		self.clePu = pow(g, self.clePriv, p)

		# Calculer le nouveau secret DH avec la clé publique distante
		secret_dh = pow(self.Dha, self.clePriv, p)

		# Conversion en octets
		longueur = (p.bit_length() + 7) // 8
		secret_dh = secret_dh.to_bytes(longueur, 'big')

		# Dériver la nouvelle clé racine et la chaîne d'envoi
		derivation = Derivation()
		self.Rk, self.Cks = derivation.root_kdf(
			self.Rk,
			secret_dh
		)

		# Retourner la nouvelle clé publique à transmettre
		return self.clePu

			
    ##############              IMPORTANT                ##############
	def preparer_envoi(self):
		derivation = Derivation()
		
		numero_message = self.Ne
		nouvelle_cle_chaine, cle_message = derivation.chaine_kdf(self.Cks)

		self.Cks = nouvelle_cle_chaine
		self.Ne += 1

		return cle_message, numero_message


	def preparer_reception(self):
		derivation = Derivation()
		
		num_message = self.Nr
		nouvelle_cle_chaine, cle_message = derivation.chaine_kdf(self.Ckr)
		
		self.Ckr = nouvelle_cle_chaine
		self.Nr += 1
		
		return cle_message, num_message
	####################################################################


	def msj_cle_chaine(self, nouvelle_cle_publique, p, g):
	    # Mémoriser la longueur de la chaîne précédente
		self.Np = self.Ne

		# Réinitialiser les compteurs
		self.Ne = 0
		self.Nr = 0

		# Mémoriser la nouvelle clé publique DH reçue
		self.Dha = nouvelle_cle_publique

		# Calculer le nouveau secret DH
		secret_dh = pow(self.Dha, self.clePriv, p)
		
		# Convertir le secret DH en octets
		longueur = (p.bit_length() + 7) // 8
		secret_dh = secret_dh.to_bytes(longueur, 'big')

		# Première dérivation : Dériver la nouvelle clé racine et la chaîne de réception
		derivation = Derivation()
		self.Rk, self.Ckr = derivation.root_kdf(
			self.Rk,
			secret_dh)
		
		
		# Générer une nouvelle paire de clés DH pour l'utilisateur locale
		generation = ClePrivee(p, g)

		self.clePriv = generation.generer_cle_privee()
		self.clePu = pow(g, self.clePriv, p)

		# Calculer le deuxième secret DH
		secret_dh = pow(self.Dha, self.clePriv, p)

		# Convertir le secret en octets
		secret_dh = secret_dh.to_bytes(longueur, 'big')

		# Deuxième dérivation : obtenir la nouvelle chaîne d'envoi
		self.Rk, self.Cks = derivation.root_kdf(
			self.Rk,
			secret_dh)
	
	
	def sauvegarder_cles_sautees(self, numero_message, cle_publique):

		derivation = Derivation()
		while self.Nr < numero_message:
			nouvelle_chaine, cle_message = derivation.chaine_kdf(self.Ckr)
			self.Ckr = nouvelle_chaine
			self.cles_sautees[(cle_publique, self.Nr)] = cle_message
			self.Nr += 1
