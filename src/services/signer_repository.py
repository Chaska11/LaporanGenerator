from models.signer import Signer

# Temporary hardcoded master data. Will be replaced by a SQLite-backed
# implementation later; callers only depend on get_all().
SIGNERS = [
    Signer(
        name="dr. Budi Santoso, M.Kes",
        position="Kepala Instalasi Farmasi",
        rank="Pembina Tk. I",
        nip="197001011999031001",
    ),
    Signer(
        name="dr. Rina Wijaya, Sp.PD",
        position="Direktur RSUD",
        rank="Pembina Utama Muda",
        nip="196505051995032001",
    ),
]


class SignerRepository:
    def get_all(self) -> list[Signer]:
        return SIGNERS
