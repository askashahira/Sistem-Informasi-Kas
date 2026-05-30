from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from kas.models import Periode, Departemen, ProgramKerja, Transaksi, ProfilUser
from datetime import date
from decimal import Decimal
import random

DEPARTEMEN_HMIF = [
    ("Badan Pengurus Harian",       "BPH",      "#6366f1"),
    ("Pendidikan",                  "DIKTI",    "#3b82f6"),
    ("Kewirausahaan",               "WIRAUSAHA","#f59e0b"),
    ("Hubungan Masyarakat",         "HUMAS",    "#10b981"),
    ("Penelitian & Pengembangan",   "LITBANG",  "#8b5cf6"),
    ("Minat & Bakat",               "MINAT",    "#ec4899"),
    ("Sosial Masyarakat",           "SOSMAS",   "#14b8a6"),
    ("Kesekretariatan",             "SEKRE",    "#f97316"),
    ("Kerohanian",                  "ROHANI",   "#84cc16"),
]

class Command(BaseCommand):
    help = 'Seed data awal HMIF Kabinet Aksara'

    def handle(self, *args, **options):
        self.stdout.write('== SiKas HMIF — Seeding Data ==\n')

        periode, _ = Periode.objects.get_or_create(
            nama='2025/2026',
            defaults={
                'tanggal_mulai': date(2025, 8, 1),
                'tanggal_selesai': date(2026, 7, 31),
                'aktif': True,
            }
        )
        self.stdout.write(f'  Periode: {periode.nama}')

        deps = []
        for nama, singkatan, warna in DEPARTEMEN_HMIF:
            dep, _ = Departemen.objects.get_or_create(
                singkatan=singkatan,
                defaults={'nama': nama, 'warna': warna}
            )
            deps.append(dep)
        self.stdout.write(f'  {len(deps)} departemen selesai')

        proker_data = [
            ("PKKMB", "berjalan", 8500000),
            ("Seminar Nasional", "rencana", 15000000),
            ("Pelatihan Internal", "selesai", 3500000),
        ]
        proker_list = []
        for dep in deps:
            for i, (nama_p, status, anggaran) in enumerate(proker_data):
                pk, _ = ProgramKerja.objects.get_or_create(
                    nama=f'{nama_p} — {dep.singkatan}',
                    departemen=dep,
                    periode=periode,
                    defaults={'anggaran': Decimal(str(anggaran)), 'status': status,
                              'tanggal_rencana': date(2025, 9+i, 15)}
                )
                proker_list.append(pk)

        pemasukan = [
            ("Dana Kemahasiswaan Semester 1", 25000000),
            ("Sponsorship Seminar Nasional", 10000000),
            ("Dana BEM Universitas", 5000000),
            ("Donasi Alumni HMIF", 3500000),
            ("Dana Kegiatan PKKMB", 2000000),
        ]
        for judul, jumlah in pemasukan:
            if not Transaksi.objects.filter(judul=judul, periode=periode).exists():
                Transaksi.objects.create(
                    judul=judul, jenis='masuk', jumlah=Decimal(str(jumlah)),
                    tanggal=date(2025, random.randint(8,10), random.randint(1,28)),
                    periode=periode, keterangan=f'Pemasukan kas: {judul}')

        pengeluaran = [
            ("Sewa aula & venue", 4500000),
            ("Konsumsi rapat rutin", 800000),
            ("Cetak spanduk & banner", 350000),
            ("Transportasi panitia", 600000),
            ("Perlengkapan kegiatan", 1200000),
            ("Fee narasumber", 2000000),
        ]
        for dep in deps:
            dep_prokers = [p for p in proker_list if p.departemen == dep]
            samples = random.sample(pengeluaran, min(3, len(pengeluaran)))
            for judul, jumlah in samples:
                key = f'{judul} ({dep.singkatan})'
                if not Transaksi.objects.filter(judul=key, periode=periode).exists():
                    Transaksi.objects.create(
                        judul=key, jenis='keluar',
                        jumlah=Decimal(str(jumlah + random.randint(-50000, 150000))),
                        tanggal=date(2025, random.randint(8,12), random.randint(1,28)),
                        departemen=dep,
                        program_kerja=random.choice(dep_prokers) if dep_prokers else None,
                        periode=periode,
                        keterangan=f'Pengeluaran departemen {dep.nama}')

        if not User.objects.filter(username='bendahara').exists():
            u = User.objects.create_superuser('bendahara', '', 'bendahara123',
                first_name='Budi', last_name='Santoso')
            ProfilUser.objects.create(user=u, role='bendahara')
            self.stdout.write('  User bendahara dibuat')

        if not User.objects.filter(username='ketua').exists():
            u = User.objects.create_user('ketua', '', 'ketua123',
                first_name='Ahmad', last_name='Fauzi', is_staff=True)
            ProfilUser.objects.create(user=u, role='ketua')
            self.stdout.write('  User ketua dibuat')

        self.stdout.write('\nSeeding selesai!')
        self.stdout.write('Login: bendahara/bendahara123 | ketua/ketua123')
