from protocole.personne import Personne

p = 281
g = 148

Alice = Personne("Alice", p, g)
Bob = Personne("Bob", p, g)

cle_privee_alice = Alice.cle_privee
cle_public_alice = Alice.cle_publique()

print("Clé privée d'Alice: ",cle_privee_alice)
print("Clé public d'Alice: ",cle_public_alice)

cle_privee_bob = Bob.cle_privee
cle_public_bob = Bob.cle_publique()

print("Clé privée de Bob: ",cle_privee_bob)
print("Clé public de Bob: ",cle_public_bob)

secret_alice = Alice.cle_secrete_partage(cle_public_bob)
secret_bob = Bob.cle_secrete_partage(cle_public_alice)

print("Secret partagé par Alice: ",secret_alice)
print("Secret partagé par Bob: ",secret_bob)

# Initialisation des Ratchets
Alice.ratchet.initialiser_role(secret_alice, p, "initiateur")
Bob.ratchet.initialiser_role(secret_bob, p, "repondeur")

# Enregistrement des clés publiques DH distantes
Alice.ratchet.Dha = cle_public_bob
Bob.ratchet.Dha = cle_public_alice

Alice.envoyer_message(Bob, "Coucou Bob, Sais-tu que je t'aime ?")
Bob.recevoir_message()

Bob.envoyer_message(Alice, "Vas te faire foutre AILLEUR ! Merci")
Alice.recevoir_message()

Alice.envoyer_message(Bob, "Une autre go te rendra ça")
Bob.recevoir_message()
