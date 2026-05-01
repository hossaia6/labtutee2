from django.core.management.base import BaseCommand
from lab.models import Degree


DCU_DEGREES = [
    # DCU Business School
    "COMBUS — Computing for Business",
    "BS — Business Studies",
    "AF — Accounting and Finance",
    "INTB — Business Studies International",
    "MINT — Marketing, Innovation and Technology",
    "DBI — Digital Business and Innovation",
    "EBF — Global Business (France)",
    "EBT — Global Business (USA)",
    "EBC — Global Business (Canada)",
    "EBG — Global Business (Germany)",
    "EBS — Global Business (Spain)",
    "GG — Gnó agus Gaeilge",
    # Science and Health
    "CES — Common Entry into Science",
    "AS — Analytical Science",
    "AC — Chemical and Pharmaceutical Sciences",
    "BT — Biotechnology",
    "EST — Environmental Science and Technology",
    "GP — Genetics and Cell Biology",
    "PHA — Physics with Biomedical Sciences",
    "AP — Applied Physics",
    "ACM — Actuarial Mathematics",
    "MS — Mathematical Sciences",
    "SSH — Sport Science and Health",
    "ATT — Athletic Therapy and Training",
    "BPY — Psychology",
    "BNGN — General Nursing",
    "BNPY — Psychiatric Nursing",
    "BNID — Intellectual Disability Nursing",
    "BNCG — Children's and General Nursing (Integrated)",
    "HMS — Health and Society",
    # Engineering and Computing
    "CECE — Common Entry into Engineering",
    "ME — Mechatronic Engineering",
    "BMED — Biomedical Engineering",
    "MEM — Mechanical and Manufacturing Engineering",
    "ECE — Electronic and Computer Engineering",
    "COMSCI — Computer Science",
    "DS — Data Science & AI",
    "EC — Enterprise Computing",
    # Humanities and Social Sciences
    "BAJH — Bachelor of Arts (Joint Honours)",
    "CS — Communication Studies",
    "JR — Journalism",
    "MMA — Multimedia",
    "ALTS — Applied Languages and Translation Studies",
    "BCL — Law and Society",
    "IR — International Relations",
    "BSSCI — Social Sciences and Cultural Innovation",
    "GSA — Global Challenges",
    # Institute of Education
    "BED — Bachelor of Education (Primary)",
    "BECE — Early Childhood Education",
    "SE — Science Education",
    "PEB — Physical Education with Biology",
    "PEM — Physical Education with Mathematics",
    "ET — Education and Training",
    "ER — Education and Training (Distance/Flexible)",
]


class Command(BaseCommand):
    help = 'Wipes all existing degrees and loads the full DCU degree list.'

    def handle(self, *args, **options):
        deleted, _ = Degree.objects.all().delete()
        self.stdout.write(f'Deleted {deleted} existing degrees.')
        for name in DCU_DEGREES:
            Degree.objects.create(name=name)
        self.stdout.write(self.style.SUCCESS(f'Created {len(DCU_DEGREES)} DCU degrees.'))