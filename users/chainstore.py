"""Persist the blockchain in the database so it survives server restarts."""
import json

from .blkchain import Blockchain
from .models import BlockModel, AuditLog


def get_chain():
    chain = Blockchain()
    saved = list(BlockModel.objects.order_by('index'))
    if saved:
        chain.chain = [json.loads(b.block_json) for b in saved]
    else:
        BlockModel.objects.create(index=1, block_json=json.dumps(chain.chain[0], sort_keys=True))
    return chain


def save_block(block):
    BlockModel.objects.create(index=block['index'], block_json=json.dumps(block, sort_keys=True))


def log_event(actor, role, action, patient_id='', detail=''):
    AuditLog.objects.create(actor=actor, role=role, action=action,
                            patient_id=str(patient_id), detail=detail)
