from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Periode(models.Model):
    nama = models.CharField(max_length=100)
    tanggal_mulai = models.DateField()
    tanggal_selesai = models.DateField()
    aktif = models.BooleanField(default=False)

    class Meta:
        ordering = ['-tanggal_mulai']
        verbose_name = 'Periode'

    def __str__(self):
        return self.nama

    def save(self, *args, **kwargs):
        if self.aktif:
            Periode.objects.exclude(pk=self.pk).update(aktif=False)
        super().save(*args, **kwargs)

    @property
    def total_pemasukan(self):
        return self.transaksi.filter(jenis='masuk').aggregate(
            total=models.Sum('jumlah'))['total'] or 0

    @property
    def total_pengeluaran(self):
        return self.transaksi.filter(jenis='keluar').aggregate(
            total=models.Sum('jumlah'))['total'] or 0

    @property
    def saldo(self):
        return self.total_pemasukan - self.total_pengeluaran


class Departemen(models.Model):
    nama = models.CharField(max_length=100)
    singkatan = models.CharField(max_length=20, blank=True)
    deskripsi = models.TextField(blank=True)
    warna = models.CharField(max_length=7, default='#6366f1')

    class Meta:
        ordering = ['nama']
        verbose_name = 'Departemen'

    def __str__(self):
        return self.nama

    def total_pengeluaran(self, periode=None):
        qs = self.transaksi.filter(jenis='keluar')
        if periode:
            qs = qs.filter(periode=periode)
        return qs.aggregate(total=models.Sum('jumlah'))['total'] or 0

    def total_anggaran(self, periode=None):
        qs = self.program_kerja.all()
        if periode:
            qs = qs.filter(periode=periode)
        return qs.aggregate(total=models.Sum('anggaran'))['total'] or 0


class ProgramKerja(models.Model):
    STATUS_CHOICES = [
        ('rencana', 'Rencana'),
        ('berjalan', 'Sedang Berjalan'),
        ('selesai', 'Selesai'),
        ('batal', 'Dibatalkan'),
    ]
    nama = models.CharField(max_length=200)
    departemen = models.ForeignKey(Departemen, on_delete=models.CASCADE, related_name='program_kerja')
    periode = models.ForeignKey(Periode, on_delete=models.CASCADE, related_name='program_kerja')
    deskripsi = models.TextField(blank=True)
    anggaran = models.DecimalField(max_digits=15, decimal_places=0, default=0)
    tanggal_rencana = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='rencana')
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['departemen', 'nama']
        verbose_name = 'Program Kerja'

    def __str__(self):
        return f"{self.nama} - {self.departemen.singkatan}"

    @property
    def realisasi(self):
        return self.transaksi.filter(jenis='keluar').aggregate(
            total=models.Sum('jumlah'))['total'] or 0

    @property
    def sisa_anggaran(self):
        return self.anggaran - self.realisasi

    @property
    def persentase_serapan(self):
        if self.anggaran == 0:
            return 0
        return round((float(self.realisasi) / float(self.anggaran)) * 100, 1)


class Transaksi(models.Model):
    JENIS_CHOICES = [
        ('masuk', 'Pemasukan'),
        ('keluar', 'Pengeluaran'),
    ]
    judul = models.CharField(max_length=200)
    jenis = models.CharField(max_length=10, choices=JENIS_CHOICES)
    jumlah = models.DecimalField(max_digits=15, decimal_places=0)
    tanggal = models.DateField(default=timezone.now)
    departemen = models.ForeignKey(
        Departemen, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='transaksi')
    program_kerja = models.ForeignKey(
        ProgramKerja, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='transaksi')
    periode = models.ForeignKey(Periode, on_delete=models.CASCADE, related_name='transaksi')
    keterangan = models.TextField(blank=True)
    bukti = models.ImageField(upload_to='bukti/', null=True, blank=True)
    dibuat_oleh = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='transaksi_dibuat')
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-tanggal', '-dibuat_pada']
        verbose_name = 'Transaksi'

    def __str__(self):
        return f"[{self.get_jenis_display()}] {self.judul}"


class Komentar(models.Model):
    transaksi = models.ForeignKey(Transaksi, on_delete=models.CASCADE, related_name='komentar')
    penulis = models.ForeignKey(User, on_delete=models.CASCADE, related_name='komentar')
    isi = models.TextField()
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['dibuat_pada']
        verbose_name = 'Komentar'

    def __str__(self):
        return f"Komentar {self.penulis.get_full_name() or self.penulis.username} - {self.transaksi.judul}"


class ProfilUser(models.Model):
    ROLE_CHOICES = [
        ('bendahara', 'Bendahara'),
        ('ketua', 'Ketua Himpunan'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='bendahara')
    foto = models.ImageField(upload_to='foto_profil/', null=True, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    @property
    def is_bendahara(self):
        return self.role == 'bendahara'

    @property
    def is_ketua(self):
        return self.role == 'ketua'
