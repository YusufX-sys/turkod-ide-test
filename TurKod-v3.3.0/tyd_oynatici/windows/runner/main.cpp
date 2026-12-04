#include <flutter/dart_project.h>
#include <flutter/flutter_view_controller.h>
#include <windows.h>

#include <cstdlib>
#include <string>

#include "flutter_window.h"
#include "utils.h"

int APIENTRY wWinMain(_In_ HINSTANCE instance, _In_opt_ HINSTANCE prev,
                      _In_ wchar_t *command_line, _In_ int show_command) {
  // Attach to console when present (e.g., 'flutter run') or create a
  // new console when running with a debugger.
  if (!::AttachConsole(ATTACH_PARENT_PROCESS) && ::IsDebuggerPresent()) {
    CreateAndAttachConsole();
  }

  // Initialize COM, so that it is available for use in the library and/or
  // plugins.
  ::CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);

  flutter::DartProject project(L"data");

  std::vector<std::string> command_line_arguments =
      GetCommandLineArguments();

  // TYD programinin pencere basligi ve boyutu: --baslik= --genislik= --yukseklik=
  std::wstring title = L"TYD program\u0131";  // "TYD programi"
  unsigned int width = 480, height = 640;
  for (const std::string& arg : command_line_arguments) {
    if (arg.rfind("--baslik=", 0) == 0) {
      std::string v = arg.substr(9);
      int n = ::MultiByteToWideChar(CP_UTF8, 0, v.c_str(), -1, nullptr, 0);
      if (n > 1) {
        std::wstring w(n - 1, L' ');
        ::MultiByteToWideChar(CP_UTF8, 0, v.c_str(), -1, &w[0], n);
        title = w;
      }
    } else if (arg.rfind("--genislik=", 0) == 0) {
      int v = atoi(arg.substr(11).c_str());
      if (v >= 120 && v <= 8000) width = v;
    } else if (arg.rfind("--yukseklik=", 0) == 0) {
      int v = atoi(arg.substr(12).c_str());
      if (v >= 120 && v <= 8000) height = v;
    }
  }

  project.set_dart_entrypoint_arguments(std::move(command_line_arguments));

  FlutterWindow window(project);
  Win32Window::Point origin(80, 60);
  Win32Window::Size size(width, height);
  if (!window.Create(title, origin, size)) {
    return EXIT_FAILURE;
  }
  window.SetQuitOnClose(true);

  ::MSG msg;
  while (::GetMessage(&msg, nullptr, 0, 0)) {
    ::TranslateMessage(&msg);
    ::DispatchMessage(&msg);
  }

  ::CoUninitialize();
  return EXIT_SUCCESS;
}
