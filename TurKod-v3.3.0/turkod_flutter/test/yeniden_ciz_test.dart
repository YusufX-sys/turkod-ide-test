import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:re_editor/re_editor.dart';
import 'package:turkod_ide/main.dart' show editoruYenidenCiz;

void main() {
  testWidgets('metin kısalınca aynı anda gelen denetim sonucu çizimi bozmaz', (t) async {
    final c = CodeLineEditingController.fromText('bir\niki\nüç\ndört');
    await t.pumpWidget(MaterialApp(home: Scaffold(body: CodeEditor(controller: c))));
    await t.pump();
    c.text = '';
    editoruYenidenCiz(c); // sekme kapanırken sorunlar temizlenir
    await t.pumpAndSettle();
    expect(t.takeException(), isNull);
    c.text = 'a\nb\nc';
    editoruYenidenCiz(c, () => false); // editör kapandıysa hiç çizilmez
    await t.pumpAndSettle();
    expect(t.takeException(), isNull);
  });
}
