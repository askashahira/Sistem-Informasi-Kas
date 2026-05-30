from django.contrib import admin
from .models import Periode, Departemen, ProgramKerja, Transaksi, Komentar, ProfilUser

@admin.register(Periode)
class PeriodeAdmin(admin.ModelAdmin):
    list_display = ['nama', 'tanggal_mulai', 'tanggal_selesai', 'aktif']
    list_editable = ['aktif']

@admin.register(Departemen)
class DepartemenAdmin(admin.ModelAdmin):
    list_display = ['nama', 'singkatan', 'warna']

@admin.register(ProgramKerja)
class ProgramKerjaAdmin(admin.ModelAdmin):
    list_display = ['nama', 'departemen', 'periode', 'anggaran', 'status']
    list_filter = ['departemen', 'periode', 'status']

@admin.register(Transaksi)
class TransaksiAdmin(admin.ModelAdmin):
    list_display = ['judul', 'jenis', 'jumlah', 'tanggal', 'departemen', 'periode']
    list_filter = ['jenis', 'departemen', 'periode']
    search_fields = ['judul', 'keterangan']

@admin.register(Komentar)
class KomentarAdmin(admin.ModelAdmin):
    list_display = ['penulis', 'transaksi', 'dibuat_pada']

@admin.register(ProfilUser)
class ProfilUserAdmin(admin.ModelAdmin):
    list_display = ['user', 'role']
