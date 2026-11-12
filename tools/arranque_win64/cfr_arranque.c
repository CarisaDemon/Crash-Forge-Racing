/* Crash Forge Racing - arranque Win64 (como el "primer inicio" de Steam).
 *
 * El juego x64 se compila con UCRT (api-ms-win-crt-*.dll / ucrtbase.dll). Windows 10/11 lo traen; Windows 7/8.1 solo si
 * tienen la actualizacion KB2999226 o el Visual C++ 2015+ instalado. Sin eso Windows ni siquiera deja arrancar el juego.
 * Este .exe (32 bits, solo msvcrt y DLL de sistema: arranca en cualquier Windows desde 7) hace:
 *   1. Windows de 32 bits -> avisa que use CrashForgeRacing.exe (version x86).
 *   2. Si falta el Universal C Runtime -> instala _CommonRedist\vcredist\vc_redist.x64.exe en silencio (Windows pide permiso
 *      una vez, como Steam) y vuelve a comprobar.
 *   3. Abre "<este nombre>-juego.exe" con los mismos argumentos y la misma carpeta, espera y devuelve su codigo de salida.
 * Pruebas (sin carteles ni permisos): CFR_ARRANQUE_PRUEBA_FALTA=1 simula que falta; CFR_ARRANQUE_PRUEBA_REDIST=<exe> usa ese
 * instalador sin pedir permisos; CFR_ARRANQUE_SIN_CARTELES=1 no muestra carteles. Todo queda en cfr_arranque.log. */
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0601
#include <windows.h>
#include <shellapi.h>
#include <stdio.h>
#include <wchar.h>

#define TITULO L"Crash Forge Racing"

static wchar_t g_dir[MAX_PATH];
static int g_sinCarteles;

static void Log(const wchar_t *fmt, ...)
{
	wchar_t ruta[MAX_PATH + 32];
	FILE *f;
	va_list ap;
	SYSTEMTIME t;

	swprintf(ruta, sizeof(ruta) / sizeof(ruta[0]), L"%lscfr_arranque.log", g_dir);
	f = _wfopen(ruta, L"a");
	if (f == NULL)
		return;
	GetLocalTime(&t);
	fwprintf(f, L"%04u-%02u-%02u %02u:%02u:%02u ", t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond);
	va_start(ap, fmt);
	vfwprintf(f, fmt, ap);
	va_end(ap);
	fputwc(L'\n', f);
	fclose(f);
}

static int Cartel(const wchar_t *texto, UINT tipo)
{
	Log(L"cartel: %ls", texto);
	if (g_sinCarteles)
		return IDOK;
	return MessageBoxW(NULL, texto, TITULO, tipo | MB_SETFOREGROUND);
}

static int Existe(const wchar_t *ruta)
{
	DWORD a = GetFileAttributesW(ruta);
	return (a != INVALID_FILE_ATTRIBUTES) && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

static int WindowsDe64(void)
{
	typedef BOOL(WINAPI * IsWow64ProcessFn)(HANDLE, PBOOL);
	IsWow64ProcessFn fn = (IsWow64ProcessFn)(void *)GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "IsWow64Process");
	BOOL wow = FALSE;

	return (fn != NULL) && fn(GetCurrentProcess(), &wow) && wow;
}

/* UCRT de 64 bits del sistema (Sysnative = System32 real visto desde un proceso de 32 bits) o junto al juego. */
static int HayUCRT(void)
{
	wchar_t ruta[MAX_PATH + 64];
	const wchar_t *prueba = _wgetenv(L"CFR_ARRANQUE_PRUEBA_FALTA");

	if ((prueba != NULL) && (prueba[0] == L'1'))
		return 0;
	if (GetWindowsDirectoryW(ruta, MAX_PATH) > 0)
	{
		wcscat(ruta, L"\\Sysnative\\ucrtbase.dll");
		if (Existe(ruta))
			return 1;
	}
	swprintf(ruta, sizeof(ruta) / sizeof(ruta[0]), L"%lsucrtbase.dll", g_dir);
	return Existe(ruta);
}

/* Devuelve el codigo de salida del instalador, o -1 si no se pudo ejecutar. */
static long InstalarRedist(void)
{
	wchar_t redist[MAX_PATH + 64];
	const wchar_t *prueba = _wgetenv(L"CFR_ARRANQUE_PRUEBA_REDIST");
	SHELLEXECUTEINFOW sei;
	DWORD codigo = (DWORD)-1;

	if (prueba != NULL)
		wcsncpy(redist, prueba, MAX_PATH + 63);
	else
		swprintf(redist, sizeof(redist) / sizeof(redist[0]), L"%ls_CommonRedist\\vcredist\\vc_redist.x64.exe", g_dir);
	redist[MAX_PATH + 63] = 0;
	if (!Existe(redist))
	{
		Log(L"no esta el instalador: %ls", redist);
		return -1;
	}

	ZeroMemory(&sei, sizeof(sei));
	sei.cbSize = sizeof(sei);
	sei.fMask = SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC;
	sei.lpVerb = (prueba != NULL) ? L"open" : L"runas";
	sei.lpFile = redist;
	sei.lpParameters = L"/install /quiet /norestart";
	sei.nShow = SW_HIDE;
	Log(L"instalando: %ls %ls", redist, sei.lpParameters);
	if (!ShellExecuteExW(&sei) || (sei.hProcess == NULL))
	{
		Log(L"no se pudo ejecutar el instalador (error %lu; permiso rechazado = 1223)", GetLastError());
		return -1;
	}
	WaitForSingleObject(sei.hProcess, INFINITE);
	GetExitCodeProcess(sei.hProcess, &codigo);
	CloseHandle(sei.hProcess);
	Log(L"instalador termino con codigo %lu", codigo);
	return (long)codigo;
}

/* Devuelve el resto de la linea de comandos despues del nombre del programa. */
static const wchar_t *Argumentos(void)
{
	const wchar_t *c = GetCommandLineW();

	if (*c == L'"')
	{
		c++;
		while (*c && (*c != L'"'))
			c++;
		if (*c == L'"')
			c++;
	}
	else
	{
		while (*c && (*c != L' ') && (*c != L'\t'))
			c++;
	}
	while ((*c == L' ') || (*c == L'\t'))
		c++;
	return c;
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR linea, int mostrar)
{
	wchar_t yo[MAX_PATH];
	wchar_t juego[MAX_PATH + 16];
	wchar_t *barra;
	wchar_t *cmd;
	const wchar_t *args;
	const wchar_t *sc = _wgetenv(L"CFR_ARRANQUE_SIN_CARTELES");
	STARTUPINFOW si;
	PROCESS_INFORMATION pi;
	DWORD codigo = 1;
	size_t largo;

	(void)inst;
	(void)prev;
	(void)linea;
	(void)mostrar;
	g_sinCarteles = (sc != NULL) && (sc[0] == L'1');

	if ((GetModuleFileNameW(NULL, yo, MAX_PATH) == 0) || (GetLastError() == ERROR_INSUFFICIENT_BUFFER))
		return 1;
	wcscpy(g_dir, yo);
	barra = wcsrchr(g_dir, L'\\');
	if (barra == NULL)
		return 1;
	barra[1] = 0;

	/* "<nombre>.exe" -> "<nombre>-juego.exe" */
	wcscpy(juego, yo);
	largo = wcslen(juego);
	if ((largo > 4) && (_wcsicmp(juego + largo - 4, L".exe") == 0))
		juego[largo - 4] = 0;
	wcscat(juego, L"-juego.exe");
	if (!Existe(juego))
	{
		Cartel(L"No se encuentra el archivo del juego junto a este programa:\n\n"
		       L"(nombre de este .exe)-juego.exe\n\nVolve a copiar la carpeta del juego completa.\n\n"
		       L"The game file next to this program is missing. Copy the whole game folder again.",
		       MB_OK | MB_ICONERROR);
		return 1;
	}

	if (!WindowsDe64())
	{
		Cartel(L"Esta version es para Windows de 64 bits.\nEn Windows de 32 bits abri CrashForgeRacing.exe.\n\n"
		       L"This version needs 64-bit Windows. On 32-bit Windows open CrashForgeRacing.exe.",
		       MB_OK | MB_ICONINFORMATION);
		return 1;
	}

	if (!HayUCRT())
	{
		long r;

		Log(L"falta el Universal C Runtime de 64 bits");
		if (Cartel(L"Primera vez en esta PC: hay que instalar un componente de Windows que el juego necesita "
		           L"(Microsoft Visual C++ / Universal C Runtime). Es una sola vez y Windows te va a pedir permiso.\n\n"
		           L"First run on this PC: a Windows component the game needs (Microsoft Visual C++ / Universal C "
		           L"Runtime) will be installed once. Windows will ask for permission.",
		           MB_OKCANCEL | MB_ICONINFORMATION) != IDOK)
			return 1;
		r = InstalarRedist();
		if (!HayUCRT() && (_wgetenv(L"CFR_ARRANQUE_PRUEBA_FALTA") == NULL))
		{
			if ((r == 3010) || (r == 1641))
				Cartel(L"Listo, pero Windows necesita reiniciar para terminar la instalacion. Reinicia la PC y volve a abrir el juego.\n\n"
				       L"Done, but Windows needs a restart to finish. Restart the PC and open the game again.",
				       MB_OK | MB_ICONINFORMATION);
			else
				Cartel(L"No se pudo instalar el componente de Windows que necesita el juego.\n\n"
				       L"Instala a mano \"Microsoft Visual C++ 2015-2022 Redistributable (x64)\" desde la pagina de Microsoft "
				       L"(en Windows 7/8.1 tambien la actualizacion KB2999226) o abri CrashForgeRacing.exe (version x86, no lo necesita).\n\n"
				       L"Could not install the Windows component the game needs. Install \"Microsoft Visual C++ 2015-2022 "
				       L"Redistributable (x64)\" from Microsoft (on Windows 7/8.1 also update KB2999226) or open CrashForgeRacing.exe.",
				       MB_OK | MB_ICONERROR);
			return 1;
		}
		Log(L"componente listo (codigo %ld)", r);
	}

	args = Argumentos();
	largo = wcslen(juego) + wcslen(args) + 8;
	cmd = (wchar_t *)HeapAlloc(GetProcessHeap(), 0, largo * sizeof(wchar_t));
	if (cmd == NULL)
		return 1;
	swprintf(cmd, largo, L"\"%ls\"%ls%ls", juego, (args[0] != 0) ? L" " : L"", args);

	/* Same window state as this program (a shortcut set to "minimized" or a hidden test also applies to the game). */
	ZeroMemory(&si, sizeof(si));
	si.cb = sizeof(si);
	GetStartupInfoW(&si);
	si.lpReserved = NULL;
	si.cbReserved2 = 0;
	si.lpReserved2 = NULL;
	si.dwFlags &= ~STARTF_USESTDHANDLES;
	ZeroMemory(&pi, sizeof(pi));
	if (!CreateProcessW(juego, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi))
	{
		DWORD e = GetLastError();
		wchar_t texto[512];

		Log(L"no se pudo abrir el juego (error %lu)", e);
		swprintf(texto, 512, L"No se pudo abrir el juego (error %lu).\n\nCould not start the game (error %lu).", e, e);
		Cartel(texto, MB_OK | MB_ICONERROR);
		return 1;
	}
	CloseHandle(pi.hThread);
	WaitForSingleObject(pi.hProcess, INFINITE);
	GetExitCodeProcess(pi.hProcess, &codigo);
	CloseHandle(pi.hProcess);
	return (int)codigo;
}
