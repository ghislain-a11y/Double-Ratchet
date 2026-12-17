import secrets

class ClePrivee:
	
	def __init__(self, p, g):
		
		self.p = p
		self.g = g                      #générateur de la classe Zp
		
	def calculer_ordre(self):
		q =1
		while pow(self.g, q, self.p) != 1:
			q += 1
		return q
		
	def generer_cle_privee(self):
		q = self.calculer_ordre()
		cle = secrets.randbelow(q - 1) + 1
		return cle
		
	
