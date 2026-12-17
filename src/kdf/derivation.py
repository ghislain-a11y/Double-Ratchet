import hmac
import hashlib
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

class Derivation:
	
	def __init__(self):
		pass


	def chaine_kdf(self, cle_chaine):
		
		#b'\x01' == représentation en octets ou conversion en octets de 1
		cle_message = hmac.new(cle_chaine, b'\x01', hashlib.sha256).digest()
		cle_chaine_suivante = hmac.new(cle_chaine, b'\x02', hashlib.sha256).digest()
		return cle_chaine_suivante, cle_message


	def root_kdf(self, cle_racine, secret_dh):
		hkdf = HKDF(
        algorithm = hashes.SHA256(),
        length=64,
        salt=cle_racine,
        info=b"DoubleRatchet Root KDF")

		resultat = hkdf.derive(secret_dh)

		nouvelle_cle_racine = resultat[:32]
		nouvelle_cle_chaine = resultat[32:]

		return nouvelle_cle_racine, nouvelle_cle_chaine



