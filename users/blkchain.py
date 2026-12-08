import hashlib
import json
from time import time

DIFFICULTY = 4  # number of leading zeros required in proof of work


class Blockchain(object):
    def __init__(self):
        self.chain = []
        self.pending_transactions = []
        # genesis block
        self.new_block(previous_hash="The Times 2999-12-31 A Block Chain Portal.", proof=100)

    def new_block(self, proof, previous_hash=None):
        block = {
            'index': len(self.chain) + 1,
            'timestamp': time(),
            'transactions': self.pending_transactions,
            'proof': proof,
            'previous_hash': previous_hash or self.hash(self.chain[-1]),
        }
        self.pending_transactions = []
        self.chain.append(block)
        return block

    @property
    def last_block(self):
        return self.chain[-1]

    def new_transaction(self, sender, recipient, image_hash, patient_id=None):
        """Record an image upload. image_hash = SHA-256 of the ENCRYPTED image."""
        self.pending_transactions.append({
            'sender': sender,
            'recipient': recipient,
            'image_hash': image_hash,
            'patient_id': patient_id,
        })
        return self.last_block['index'] + 1

    def hash(self, block):
        block_string = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    # ---- proof of work ----
    @staticmethod
    def valid_proof(last_proof, proof):
        guess = f"{last_proof}{proof}".encode()
        return hashlib.sha256(guess).hexdigest()[:DIFFICULTY] == "0" * DIFFICULTY

    def proof_of_work(self, last_proof):
        proof = 0
        while not self.valid_proof(last_proof, proof):
            proof += 1
        return proof

    # ---- validation ----
    def is_valid(self):
        """Recompute every link. Returns (True, None) or (False, index_of_bad_block)."""
        for i in range(1, len(self.chain)):
            prev, cur = self.chain[i - 1], self.chain[i]
            if cur['previous_hash'] != self.hash(prev):
                return False, cur['index']
            if not self.valid_proof(prev['proof'], cur['proof']):
                return False, cur['index']
        return True, None

    def find_hash(self, image_hash):
        """Return the block index that registered this image hash, or None."""
        for block in self.chain:
            for tx in block['transactions']:
                if tx.get('image_hash') == image_hash:
                    return block['index']
        return None
