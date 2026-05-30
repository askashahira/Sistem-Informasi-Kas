from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.core.paginator import Paginator
from .models import Periode, Departemen, ProgramKerja, Transaksi, Komentar, ProfilUser
import json

# ─── Helpers ──────────────────────────────────────────────────────────────────

def get_periode_aktif():
    return Periode.objects.filter(aktif=True).first()

def get_user_role(user):
    try:
        return user.profil.role
    except:
        return 'bendahara'  # default superuser = bendahara

def is_bendahara(user):
    if user.is_superuser:
        return True
    try:
        return user.profil.role == 'bendahara'
    except:
        return False

def is_ketua(user):
    try:
        return user.profil.role == 'ketua'
    except:
        return False

# ─── PUBLIC VIEWS ─────────────────────────────────────────────────────────────

def landing(request):
    periode = get_periode_aktif()
    departemen_list = []
    chart_labels = []
    chart_data = []
    chart_colors = []
    transaksi_terbaru = []
    saldo = total_masuk = total_keluar = 0

    if periode:
        saldo = periode.saldo
        total_masuk = periode.total_pemasukan
        total_keluar = periode.total_pengeluaran

        for dep in Departemen.objects.all():
            total = dep.total_pengeluaran(periode)
            anggaran = dep.total_anggaran(periode)
            if total > 0 or anggaran > 0:
                departemen_list.append({
                    'obj': dep,
                    'total': total,
                    'anggaran': anggaran,
                    'persen': round((float(total) / float(anggaran) * 100), 1) if anggaran > 0 else 0,
                })
                chart_labels.append(dep.singkatan or dep.nama)
                chart_data.append(float(total))
                chart_colors.append(dep.warna)

        transaksi_terbaru = Transaksi.objects.filter(periode=periode).select_related('departemen')[:10]

    return render(request, 'kas/landing.html', {
        'periode': periode,
        'saldo': saldo,
        'total_masuk': total_masuk,
        'total_keluar': total_keluar,
        'departemen_list': departemen_list,
        'transaksi_terbaru': transaksi_terbaru,
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
        'chart_colors': json.dumps(chart_colors),
    })


def departemen_detail(request, pk):
    dep = get_object_or_404(Departemen, pk=pk)
    periode = get_periode_aktif()
    proker_list = ProgramKerja.objects.filter(departemen=dep)
    transaksi_list = Transaksi.objects.filter(departemen=dep, jenis='keluar')
    if periode:
        proker_list = proker_list.filter(periode=periode)
        transaksi_list = transaksi_list.filter(periode=periode)

    return render(request, 'kas/departemen_detail.html', {
        'dep': dep,
        'periode': periode,
        'proker_list': proker_list,
        'transaksi_list': transaksi_list,
        'total_pengeluaran': dep.total_pengeluaran(periode),
        'total_anggaran': dep.total_anggaran(periode),
    })


def riwayat_transaksi(request):
    periode = get_periode_aktif()
    transaksi_qs = Transaksi.objects.select_related('departemen', 'program_kerja')
    if periode:
        transaksi_qs = transaksi_qs.filter(periode=periode)

    jenis_filter = request.GET.get('jenis', '')
    dep_filter = request.GET.get('dep', '')
    if jenis_filter:
        transaksi_qs = transaksi_qs.filter(jenis=jenis_filter)
    if dep_filter:
        transaksi_qs = transaksi_qs.filter(departemen_id=dep_filter)

    paginator = Paginator(transaksi_qs, 20)
    transaksi_page = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'kas/riwayat.html', {
        'periode': periode,
        'transaksi_page': transaksi_page,
        'departemen_list': Departemen.objects.all(),
        'jenis_filter': jenis_filter,
        'dep_filter': dep_filter,
    })


# ─── AUTH ─────────────────────────────────────────────────────────────────────

def admin_login(request):
    if request.user.is_authenticated:
        return redirect('admin_dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user and user.is_active and (user.is_staff or user.is_superuser or hasattr(user, 'profil')):
            login(request, user)
            return redirect('admin_dashboard')
        messages.error(request, 'Username atau password salah, atau akun tidak memiliki akses.')
    return render(request, 'admin_panel/login.html')


@login_required
def admin_logout(request):
    logout(request)
    return redirect('landing')


# ─── ADMIN DASHBOARD ──────────────────────────────────────────────────────────

@login_required
def admin_dashboard(request):
    periode = get_periode_aktif()
    semua_periode = Periode.objects.all()
    departemen_stats = []
    monthly_data = {'labels': [], 'masuk': [], 'keluar': []}

    if periode:
        for dep in Departemen.objects.all():
            total = dep.total_pengeluaran(periode)
            anggaran = dep.total_anggaran(periode)
            departemen_stats.append({
                'obj': dep,
                'total': total,
                'anggaran': anggaran,
                'persen': round((float(total) / float(anggaran) * 100), 1) if anggaran > 0 else 0,
                'jumlah_proker': dep.program_kerja.filter(periode=periode).count(),
            })

        from django.db.models.functions import TruncMonth
        monthly = (Transaksi.objects
            .filter(periode=periode)
            .annotate(bulan=TruncMonth('tanggal'))
            .values('bulan', 'jenis')
            .annotate(total=Sum('jumlah'))
            .order_by('bulan'))

        bulan_map = {}
        for item in monthly:
            key = item['bulan'].strftime('%b %Y') if item['bulan'] else ''
            if key not in bulan_map:
                bulan_map[key] = {'masuk': 0, 'keluar': 0}
            bulan_map[key][item['jenis']] = float(item['total'])

        for k, v in bulan_map.items():
            monthly_data['labels'].append(k)
            monthly_data['masuk'].append(v['masuk'])
            monthly_data['keluar'].append(v['keluar'])

    transaksi_terbaru = Transaksi.objects.select_related('departemen').all()[:8]

    return render(request, 'admin_panel/dashboard.html', {
        'periode': periode,
        'semua_periode': semua_periode,
        'departemen_stats': departemen_stats,
        'transaksi_terbaru': transaksi_terbaru,
        'monthly_data': json.dumps(monthly_data),
        'user_role': get_user_role(request.user),
        'is_bendahara': is_bendahara(request.user),
        'total_transaksi': Transaksi.objects.filter(periode=periode).count() if periode else 0,
        'total_proker': ProgramKerja.objects.filter(periode=periode).count() if periode else 0,
    })


# ─── TRANSAKSI ────────────────────────────────────────────────────────────────

@login_required
def transaksi_list(request):
    periode = get_periode_aktif()
    qs = Transaksi.objects.select_related('departemen', 'program_kerja', 'dibuat_oleh').prefetch_related('komentar')
    if periode:
        qs = qs.filter(periode=periode)

    jenis = request.GET.get('jenis', '')
    dep = request.GET.get('dep', '')
    q = request.GET.get('q', '')
    if jenis:
        qs = qs.filter(jenis=jenis)
    if dep:
        qs = qs.filter(departemen_id=dep)
    if q:
        qs = qs.filter(Q(judul__icontains=q) | Q(keterangan__icontains=q))

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'admin_panel/transaksi_list.html', {
        'page_obj': page_obj,
        'departemen_list': Departemen.objects.all(),
        'periode': periode,
        'jenis': jenis, 'dep': dep, 'q': q,
        'is_bendahara': is_bendahara(request.user),
        'user_role': get_user_role(request.user),
    })


@login_required
def transaksi_detail(request, pk):
    """Detail transaksi — tempat ketua bisa beri komentar."""
    t = get_object_or_404(Transaksi, pk=pk)
    if request.method == 'POST':
        isi = request.POST.get('isi', '').strip()
        komentar_id = request.POST.get('komentar_id')
        action = request.POST.get('action', 'tambah')

        if action == 'hapus' and komentar_id:
            k = get_object_or_404(Komentar, pk=komentar_id, penulis=request.user)
            k.delete()
            messages.success(request, 'Komentar dihapus.')
        elif action == 'edit' and komentar_id and isi:
            k = get_object_or_404(Komentar, pk=komentar_id, penulis=request.user)
            k.isi = isi
            k.save()
            messages.success(request, 'Komentar diperbarui.')
        elif isi:
            Komentar.objects.create(transaksi=t, penulis=request.user, isi=isi)
            messages.success(request, 'Komentar ditambahkan.')
        return redirect('transaksi_detail', pk=pk)

    return render(request, 'admin_panel/transaksi_detail.html', {
        'transaksi': t,
        'komentar_list': t.komentar.select_related('penulis').all(),
        'is_bendahara': is_bendahara(request.user),
        'user_role': get_user_role(request.user),
    })


@login_required
def transaksi_create(request):
    if not is_bendahara(request.user):
        messages.error(request, 'Hanya bendahara yang dapat menambah transaksi.')
        return redirect('transaksi_list')

    periode = get_periode_aktif()
    if request.method == 'POST':
        try:
            t = Transaksi(
                judul=request.POST['judul'],
                jenis=request.POST['jenis'],
                jumlah=request.POST['jumlah'],
                tanggal=request.POST['tanggal'],
                keterangan=request.POST.get('keterangan', ''),
                periode=periode,
                dibuat_oleh=request.user,
            )
            dep_id = request.POST.get('departemen')
            if dep_id:
                t.departemen = Departemen.objects.get(pk=dep_id)
            pk_id = request.POST.get('program_kerja')
            if pk_id:
                t.program_kerja = ProgramKerja.objects.get(pk=pk_id)
            if 'bukti' in request.FILES:
                t.bukti = request.FILES['bukti']
            t.save()
            messages.success(request, 'Transaksi berhasil ditambahkan.')
            return redirect('transaksi_list')
        except Exception as e:
            messages.error(request, f'Gagal menyimpan: {e}')

    return render(request, 'admin_panel/transaksi_form.html', {
        'departemen_list': Departemen.objects.all(),
        'proker_list': ProgramKerja.objects.filter(periode=periode) if periode else [],
        'periode': periode,
        'action': 'Tambah',
    })


@login_required
def transaksi_edit(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Hanya bendahara yang dapat mengubah transaksi.')
        return redirect('transaksi_list')

    t = get_object_or_404(Transaksi, pk=pk)
    periode = get_periode_aktif()
    if request.method == 'POST':
        try:
            t.judul = request.POST['judul']
            t.jenis = request.POST['jenis']
            t.jumlah = request.POST['jumlah']
            t.tanggal = request.POST['tanggal']
            t.keterangan = request.POST.get('keterangan', '')
            dep_id = request.POST.get('departemen')
            t.departemen = Departemen.objects.get(pk=dep_id) if dep_id else None
            pk_id = request.POST.get('program_kerja')
            t.program_kerja = ProgramKerja.objects.get(pk=pk_id) if pk_id else None
            if 'bukti' in request.FILES:
                t.bukti = request.FILES['bukti']
            t.save()
            messages.success(request, 'Transaksi berhasil diperbarui.')
            return redirect('transaksi_list')
        except Exception as e:
            messages.error(request, f'Gagal memperbarui: {e}')

    return render(request, 'admin_panel/transaksi_form.html', {
        'transaksi': t,
        'departemen_list': Departemen.objects.all(),
        'proker_list': ProgramKerja.objects.filter(periode=periode) if periode else [],
        'periode': periode,
        'action': 'Edit',
    })


@login_required
def transaksi_delete(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Hanya bendahara yang dapat menghapus transaksi.')
        return redirect('transaksi_list')
    t = get_object_or_404(Transaksi, pk=pk)
    if request.method == 'POST':
        t.delete()
        messages.success(request, 'Transaksi berhasil dihapus.')
    return redirect('transaksi_list')


# ─── PROGRAM KERJA ────────────────────────────────────────────────────────────

@login_required
def proker_list(request):
    periode = get_periode_aktif()
    qs = ProgramKerja.objects.select_related('departemen', 'periode').all()
    if periode:
        qs = qs.filter(periode=periode)
    dep = request.GET.get('dep', '')
    status = request.GET.get('status', '')
    if dep:
        qs = qs.filter(departemen_id=dep)
    if status:
        qs = qs.filter(status=status)
    return render(request, 'admin_panel/proker_list.html', {
        'proker_list': qs,
        'departemen_list': Departemen.objects.all(),
        'periode': periode,
        'dep': dep, 'status': status,
        'status_choices': ProgramKerja.STATUS_CHOICES,
        'is_bendahara': is_bendahara(request.user),
    })


@login_required
def proker_create(request):
    if not is_bendahara(request.user):
        messages.error(request, 'Hanya bendahara yang dapat menambah program kerja.')
        return redirect('proker_list')
    periode = get_periode_aktif()
    if request.method == 'POST':
        try:
            ProgramKerja.objects.create(
                nama=request.POST['nama'],
                departemen=Departemen.objects.get(pk=request.POST['departemen']),
                periode=periode,
                deskripsi=request.POST.get('deskripsi', ''),
                anggaran=request.POST.get('anggaran', 0),
                tanggal_rencana=request.POST.get('tanggal_rencana') or None,
                status=request.POST.get('status', 'rencana'),
            )
            messages.success(request, 'Program kerja berhasil ditambahkan.')
            return redirect('proker_list')
        except Exception as e:
            messages.error(request, f'Gagal menyimpan: {e}')
    return render(request, 'admin_panel/proker_form.html', {
        'departemen_list': Departemen.objects.all(),
        'status_choices': ProgramKerja.STATUS_CHOICES,
        'periode': periode, 'action': 'Tambah',
    })


@login_required
def proker_edit(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Hanya bendahara yang dapat mengubah program kerja.')
        return redirect('proker_list')
    proker = get_object_or_404(ProgramKerja, pk=pk)
    if request.method == 'POST':
        try:
            proker.nama = request.POST['nama']
            proker.departemen = Departemen.objects.get(pk=request.POST['departemen'])
            proker.deskripsi = request.POST.get('deskripsi', '')
            proker.anggaran = request.POST.get('anggaran', 0)
            proker.tanggal_rencana = request.POST.get('tanggal_rencana') or None
            proker.status = request.POST.get('status', 'rencana')
            proker.save()
            messages.success(request, 'Program kerja berhasil diperbarui.')
            return redirect('proker_list')
        except Exception as e:
            messages.error(request, f'Gagal memperbarui: {e}')
    return render(request, 'admin_panel/proker_form.html', {
        'proker': proker,
        'departemen_list': Departemen.objects.all(),
        'status_choices': ProgramKerja.STATUS_CHOICES,
        'periode': proker.periode, 'action': 'Edit',
    })


@login_required
def proker_delete(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Hanya bendahara yang dapat menghapus program kerja.')
        return redirect('proker_list')
    proker = get_object_or_404(ProgramKerja, pk=pk)
    if request.method == 'POST':
        proker.delete()
        messages.success(request, 'Program kerja berhasil dihapus.')
    return redirect('proker_list')


# ─── DEPARTEMEN ADMIN ─────────────────────────────────────────────────────────

@login_required
def departemen_admin_list(request):
    deps = Departemen.objects.annotate(jumlah_proker=Count('program_kerja'))
    return render(request, 'admin_panel/departemen_list.html', {
        'deps': deps,
        'is_bendahara': is_bendahara(request.user),
    })


@login_required
def departemen_admin_create(request):
    if not is_bendahara(request.user):
        messages.error(request, 'Akses ditolak.')
        return redirect('departemen_admin_list')
    if request.method == 'POST':
        Departemen.objects.create(
            nama=request.POST['nama'],
            singkatan=request.POST.get('singkatan', ''),
            deskripsi=request.POST.get('deskripsi', ''),
            warna=request.POST.get('warna', '#6366f1'),
        )
        messages.success(request, 'Departemen berhasil ditambahkan.')
        return redirect('departemen_admin_list')
    return render(request, 'admin_panel/departemen_form.html', {'action': 'Tambah'})


@login_required
def departemen_admin_edit(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Akses ditolak.')
        return redirect('departemen_admin_list')
    dep = get_object_or_404(Departemen, pk=pk)
    if request.method == 'POST':
        dep.nama = request.POST['nama']
        dep.singkatan = request.POST.get('singkatan', '')
        dep.deskripsi = request.POST.get('deskripsi', '')
        dep.warna = request.POST.get('warna', '#6366f1')
        dep.save()
        messages.success(request, 'Departemen berhasil diperbarui.')
        return redirect('departemen_admin_list')
    return render(request, 'admin_panel/departemen_form.html', {'dep': dep, 'action': 'Edit'})


@login_required
def departemen_admin_delete(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Akses ditolak.')
        return redirect('departemen_admin_list')
    dep = get_object_or_404(Departemen, pk=pk)
    if request.method == 'POST':
        dep.delete()
        messages.success(request, 'Departemen berhasil dihapus.')
    return redirect('departemen_admin_list')


# ─── MANAJEMEN USER (bendahara only) ──────────────────────────────────────────

@login_required
def user_list(request):
    if not is_bendahara(request.user):
        messages.error(request, 'Akses ditolak.')
        return redirect('admin_dashboard')
    users = User.objects.filter(is_active=True).select_related('profil').exclude(is_superuser=True)
    return render(request, 'admin_panel/user_list.html', {'users': users})


@login_required
def user_create(request):
    if not is_bendahara(request.user):
        messages.error(request, 'Akses ditolak.')
        return redirect('admin_dashboard')
    if request.method == 'POST':
        try:
            username = request.POST['username']
            password = request.POST['password']
            nama_depan = request.POST.get('first_name', '')
            nama_belakang = request.POST.get('last_name', '')
            role = request.POST.get('role', 'bendahara')
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username sudah digunakan.')
            else:
                u = User.objects.create_user(
                    username=username, password=password,
                    first_name=nama_depan, last_name=nama_belakang,
                    is_staff=True,
                )
                ProfilUser.objects.create(user=u, role=role)
                messages.success(request, f'User {username} berhasil dibuat.')
                return redirect('user_list')
        except Exception as e:
            messages.error(request, f'Gagal membuat user: {e}')
    return render(request, 'admin_panel/user_form.html', {
        'action': 'Tambah',
        'role_choices': ProfilUser.ROLE_CHOICES,
    })


@login_required
def user_edit(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Akses ditolak.')
        return redirect('admin_dashboard')
    u = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        u.first_name = request.POST.get('first_name', '')
        u.last_name = request.POST.get('last_name', '')
        role = request.POST.get('role', 'bendahara')
        new_pass = request.POST.get('password', '')
        if new_pass:
            u.set_password(new_pass)
        u.save()
        profil, _ = ProfilUser.objects.get_or_create(user=u)
        profil.role = role
        profil.save()
        messages.success(request, 'User berhasil diperbarui.')
        return redirect('user_list')
    return render(request, 'admin_panel/user_form.html', {
        'u': u,
        'action': 'Edit',
        'role_choices': ProfilUser.ROLE_CHOICES,
        'current_role': get_user_role(u),
    })


@login_required
def user_delete(request, pk):
    if not is_bendahara(request.user):
        messages.error(request, 'Akses ditolak.')
        return redirect('admin_dashboard')
    u = get_object_or_404(User, pk=pk)
    if request.method == 'POST' and u != request.user:
        u.delete()
        messages.success(request, 'User berhasil dihapus.')
    return redirect('user_list')


# ─── EXPORT ───────────────────────────────────────────────────────────────────

@login_required
def export_excel(request):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    periode = get_periode_aktif()
    wb = openpyxl.Workbook()
    header_fill = PatternFill('solid', fgColor='1a1a2e')
    header_font = Font(color='FFFFFF', bold=True, size=11)
    thin = Side(style='thin', color='CCCCCC')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Sheet 1: Semua transaksi
    ws1 = wb.active
    ws1.title = 'Transaksi'
    ws1['A1'] = 'LAPORAN KEUANGAN HMIF — KABINET AKSARA'
    ws1['A1'].font = Font(bold=True, size=14)
    ws1.merge_cells('A1:H1')
    ws1['A2'] = f'Periode: {periode.nama if periode else "-"}  |  Dicetak: {timezone.now().strftime("%d %B %Y %H:%M WIB")}'
    ws1['A2'].font = Font(italic=True, size=10)
    ws1.merge_cells('A2:H2')
    ws1.append([])

    headers = ['No', 'Tanggal', 'Judul', 'Jenis', 'Departemen', 'Program Kerja', 'Jumlah (Rp)', 'Keterangan']
    ws1.append(headers)
    for col_num, h in enumerate(headers, 1):
        cell = ws1.cell(row=4, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        cell.border = border

    transaksi_qs = Transaksi.objects.select_related('departemen', 'program_kerja')
    if periode:
        transaksi_qs = transaksi_qs.filter(periode=periode)

    total_masuk = total_keluar = 0
    for i, t in enumerate(transaksi_qs, 1):
        ws1.append([
            i, t.tanggal.strftime('%d/%m/%Y'), t.judul,
            t.get_jenis_display(),
            t.departemen.nama if t.departemen else '-',
            t.program_kerja.nama if t.program_kerja else '-',
            float(t.jumlah), t.keterangan,
        ])
        rn = ws1.max_row
        for col in range(1, 9):
            ws1.cell(rn, col).border = border
        fill_color = 'E8F5E9' if t.jenis == 'masuk' else 'FFEBEE'
        ws1.cell(rn, 7).fill = PatternFill('solid', fgColor=fill_color)
        ws1.cell(rn, 7).number_format = '#,##0'
        if t.jenis == 'masuk':
            total_masuk += float(t.jumlah)
        else:
            total_keluar += float(t.jumlah)

    ws1.append([])
    for label, val in [('Total Pemasukan', total_masuk), ('Total Pengeluaran', total_keluar), ('Saldo Akhir', total_masuk - total_keluar)]:
        ws1.append(['', '', '', '', '', '', label, val])
        rn = ws1.max_row
        ws1.cell(rn, 7).font = Font(bold=True)
        ws1.cell(rn, 8).font = Font(bold=True)
        ws1.cell(rn, 8).number_format = '#,##0'

    for i, w in enumerate([5, 12, 35, 12, 22, 30, 18, 30], 1):
        ws1.column_dimensions[get_column_letter(i)].width = w

    # Sheet 2: Per departemen
    ws2 = wb.create_sheet('Per Departemen')
    ws2['A1'] = 'REKAPITULASI PER DEPARTEMEN'
    ws2['A1'].font = Font(bold=True, size=13)
    ws2.merge_cells('A1:F1')
    ws2.append([])
    dep_headers = ['Departemen', 'Singkatan', 'Anggaran (Rp)', 'Realisasi (Rp)', 'Sisa (Rp)', 'Serapan (%)']
    ws2.append(dep_headers)
    for col_num, h in enumerate(dep_headers, 1):
        cell = ws2.cell(row=3, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    for dep in Departemen.objects.all():
        anggaran = float(dep.total_anggaran(periode))
        realisasi = float(dep.total_pengeluaran(periode))
        sisa = anggaran - realisasi
        persen = round((realisasi / anggaran * 100), 1) if anggaran > 0 else 0
        ws2.append([dep.nama, dep.singkatan, anggaran, realisasi, sisa, persen])
        rn = ws2.max_row
        for col in [3, 4, 5]:
            ws2.cell(rn, col).number_format = '#,##0'
        ws2.cell(rn, 6).number_format = '0.0"%"'

    for i, w in enumerate([30, 15, 20, 20, 20, 15], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    # Sheet 3: Komentar
    ws3 = wb.create_sheet('Komentar Ketua')
    ws3['A1'] = 'CATATAN & KOMENTAR KETUA HIMPUNAN'
    ws3['A1'].font = Font(bold=True, size=13)
    ws3.merge_cells('A1:E1')
    ws3.append([])
    kom_headers = ['Transaksi', 'Penulis', 'Role', 'Komentar', 'Waktu']
    ws3.append(kom_headers)
    for col_num, h in enumerate(kom_headers, 1):
        cell = ws3.cell(row=3, column=col_num)
        cell.fill = header_fill
        cell.font = header_font

    for k in Komentar.objects.select_related('transaksi', 'penulis', 'penulis__profil').all():
        role = get_user_role(k.penulis)
        ws3.append([
            k.transaksi.judul,
            k.penulis.get_full_name() or k.penulis.username,
            'Ketua' if role == 'ketua' else 'Bendahara',
            k.isi,
            k.dibuat_pada.strftime('%d/%m/%Y %H:%M'),
        ])

    for i, w in enumerate([35, 20, 12, 50, 18], 1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    fname = f"laporan_hmif_aksara_{periode.nama if periode else 'all'}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{fname}"'
    wb.save(response)
    return response


@login_required
def export_pdf(request):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    import io

    periode = get_periode_aktif()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4),
                            rightMargin=1.5*cm, leftMargin=1.5*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)

    styles = getSampleStyleSheet()
    primary = colors.HexColor('#1a1a2e')
    green = colors.HexColor('#10b981')
    red = colors.HexColor('#ef4444')
    light = colors.HexColor('#f8f9fa')
    mid = colors.HexColor('#e9ecef')

    title_s = ParagraphStyle('T', parent=styles['Title'], fontSize=16, textColor=primary, spaceAfter=2, alignment=TA_CENTER)
    sub_s = ParagraphStyle('S', parent=styles['Normal'], fontSize=9, textColor=colors.gray, spaceAfter=2, alignment=TA_CENTER)
    sec_s = ParagraphStyle('Sec', parent=styles['Heading2'], fontSize=11, textColor=primary, spaceBefore=14, spaceAfter=6)

    story = []
    story.append(Paragraph('LAPORAN KEUANGAN — HMIF KABINET AKSARA', title_s))
    story.append(Paragraph(f'Periode: {periode.nama if periode else "-"}', sub_s))
    story.append(Paragraph(f'Dicetak: {timezone.now().strftime("%d %B %Y, %H:%M WIB")}', sub_s))
    story.append(HRFlowable(width='100%', thickness=1, color=primary, spaceAfter=10))

    # Ringkasan
    if periode:
        sd = [
            ['Total Pemasukan', 'Total Pengeluaran', 'Saldo Akhir'],
            [f'Rp {int(periode.total_pemasukan):,}'.replace(',', '.'),
             f'Rp {int(periode.total_pengeluaran):,}'.replace(',', '.'),
             f'Rp {int(periode.saldo):,}'.replace(',', '.')],
        ]
        st = Table(sd, colWidths=[8*cm, 8*cm, 8*cm])
        st.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), primary),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,-1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BACKGROUND', (0,1), (0,1), colors.HexColor('#f0fdf4')),
            ('BACKGROUND', (1,1), (1,1), colors.HexColor('#fff1f2')),
            ('TEXTCOLOR', (0,1), (0,1), green),
            ('TEXTCOLOR', (1,1), (1,1), red),
            ('GRID', (0,0), (-1,-1), 0.5, mid),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ]))
        story.append(st)
        story.append(Spacer(1, 0.4*cm))

    # Per departemen
    story.append(Paragraph('Rekapitulasi per Departemen', sec_s))
    dh = [['Departemen', 'Anggaran (Rp)', 'Realisasi (Rp)', 'Sisa (Rp)', 'Serapan']]
    dr = []
    for dep in Departemen.objects.all():
        anggaran = int(dep.total_anggaran(periode))
        realisasi = int(dep.total_pengeluaran(periode))
        persen = round((realisasi / anggaran * 100), 1) if anggaran > 0 else 0
        dr.append([dep.nama,
            f'Rp {anggaran:,}'.replace(',', '.'),
            f'Rp {realisasi:,}'.replace(',', '.'),
            f'Rp {anggaran-realisasi:,}'.replace(',', '.'),
            f'{persen}%'])
    dt = Table(dh + dr, colWidths=[6*cm, 5*cm, 5*cm, 5*cm, 3*cm])
    dt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), primary),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('ALIGN', (0,0), (0,-1), 'LEFT'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, light]),
        ('GRID', (0,0), (-1,-1), 0.5, mid),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(dt)
    story.append(Spacer(1, 0.4*cm))

    # Transaksi
    story.append(Paragraph('Rincian Transaksi', sec_s))
    th = [['No', 'Tanggal', 'Judul', 'Jenis', 'Departemen', 'Jumlah (Rp)']]
    tr_rows = []
    transaksi_qs = Transaksi.objects.select_related('departemen')
    if periode:
        transaksi_qs = transaksi_qs.filter(periode=periode)
    for i, t in enumerate(transaksi_qs, 1):
        tr_rows.append([
            str(i), t.tanggal.strftime('%d/%m/%Y'),
            t.judul[:42] + ('…' if len(t.judul) > 42 else ''),
            t.get_jenis_display(),
            t.departemen.singkatan if t.departemen else '-',
            f'Rp {int(t.jumlah):,}'.replace(',', '.'),
        ])
    row_styles = []
    for idx, row in enumerate(tr_rows, 1):
        color = colors.HexColor('#f0fdf4') if row[3] == 'Pemasukan' else colors.HexColor('#fff1f2')
        row_styles.append(('BACKGROUND', (0, idx), (-1, idx), color))

    tt = Table(th + tr_rows, colWidths=[1*cm, 3*cm, 9*cm, 3.5*cm, 3.5*cm, 5*cm], repeatRows=1)
    tt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), primary),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('ALIGN', (0,0), (0,-1), 'CENTER'),
        ('ALIGN', (5,0), (5,-1), 'RIGHT'),
        ('GRID', (0,0), (-1,-1), 0.5, mid),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
    ] + row_styles))
    story.append(tt)

    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    fname = f"laporan_hmif_aksara_{periode.nama if periode else 'all'}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{fname}"'
    return response


@login_required
def get_proker_by_dep(request):
    dep_id = request.GET.get('dep_id')
    periode = get_periode_aktif()
    proker = ProgramKerja.objects.filter(departemen_id=dep_id)
    if periode:
        proker = proker.filter(periode=periode)
    return JsonResponse({'proker': [{'id': p.pk, 'nama': p.nama} for p in proker]})

@login_required
def profil_saya(request):
    user = request.user
    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', '').strip()
        user.last_name = request.POST.get('last_name', '').strip()
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if new_password:
            if new_password != confirm_password:
                messages.error(request, 'Konfirmasi password tidak cocok.')
                return redirect('profil_saya')
            if len(new_password) < 6:
                messages.error(request, 'Password minimal 6 karakter.')
                return redirect('profil_saya')
            user.set_password(new_password)
            user.save()
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, user)
            messages.success(request, 'Profil dan password berhasil diperbarui.')
        else:
            user.save()
            messages.success(request, 'Profil berhasil diperbarui.')

        return redirect('profil_saya')

    return render(request, 'admin_panel/profil.html', {
        'is_bendahara': is_bendahara(request.user),
        'user_role': get_user_role(request.user),
    })