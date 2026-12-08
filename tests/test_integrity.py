import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('bible', ROOT/'scripts/bible.py')
bible = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bible)


class VaultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = bible.load_source(ROOT/'sources')
        cls.tmp = tempfile.TemporaryDirectory()
        cls.vault = Path(cls.tmp.name)/'vault'
        bible.generate(cls.data,cls.vault)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_source_and_all_verses_independently(self):
        count = 0
        for b in self.data['books']:
            for c, verses in b['chapters'].items():
                text = (self.vault/bible.chapter_path(b,c)).read_text()
                # Comparação independente do renderizador: número, texto e ID.
                found = re.findall(r'^\*\*(\d+)\.\*\* (.*?) \^(\d+)$',text,re.M)
                self.assertEqual(found,[(str(v['v']),v['t'],str(v['v'])) for v in verses])
                count += len(found)
        self.assertEqual(count,35816)

    def test_links_canon_and_plan(self):
        result = bible.validate(self.data,self.vault)
        self.assertEqual(result['capitulos'],1334)
        self.assertEqual(result['links_quebrados'],0)
        months = bible.reading_months(self.data)
        self.assertEqual(len(months),18)
        self.assertTrue(all(len(m) in (74,75) for m in months))
        for m in months:
            self.assertTrue(all(len(m[d*len(m)//30:(d+1)*len(m)//30]) in (2,3) for d in range(30)))

    def snapshot(self):
        return {p.relative_to(self.vault):hashlib.sha256(p.read_bytes()).hexdigest() for p in self.vault.rglob('*') if p.is_file()}

    def test_idempotence(self):
        before = self.snapshot()
        self.assertEqual(bible.generate(self.data,self.vault),0)
        self.assertEqual(before,self.snapshot())

    def test_preserve_personal_yaml_checkboxes_and_custom_notes(self):
        p = self.vault/bible.chapter_path(self.data['books'][0],'1')
        original = p.read_bytes()
        plan = self.vault/'11 - Plano de Leitura/Mês 01.md'
        original_plan = plan.read_bytes()
        index = self.vault/'00 - Índice Geral.md'
        original_index = index.read_bytes()
        custom = self.vault/'10 - Minhas Anotações/Minha nota.md'
        try:
            modified = original.replace(b'status_leitura: nao_iniciado', b'status_leitura: lido').replace(b'categoria: biblia',b'categoria: biblia\nminha_propriedade: preservar') + '\nMinha anotação pessoal: não substituir.\n'.encode()
            p.write_bytes(modified)
            plan.write_bytes(original_plan.replace(b'- [ ]',b'- [x]',1))
            index.write_bytes(original_index+b'\nMinha observacao\n')
            custom.write_text('Uma nota pessoal.\n')
            bible.generate(self.data,self.vault)
            self.assertEqual(p.read_bytes(),modified)
            self.assertEqual(plan.read_bytes(),original_plan.replace(b'- [ ]',b'- [x]',1))
            self.assertEqual(index.read_bytes(),original_index+b'\nMinha observacao\n')
            self.assertEqual(custom.read_text(),'Uma nota pessoal.\n')
            self.assertEqual(len(bible.completed(self.data,self.vault)),1)
        finally:
            p.write_bytes(original); plan.write_bytes(original_plan); index.write_bytes(original_index)
            custom.unlink(missing_ok=True)
            bible.progress(self.data,self.vault)

    def test_source_update_preserves_personal_content(self):
        p = self.vault/bible.chapter_path(self.data['books'][0],'1')
        original = p.read_bytes()
        updated_source = copy.deepcopy(self.data)
        updated_source['books'][0]['chapters']['1'][0]['t'] += ' [Teste de atualização]'
        suffix = '\nObservação pessoal persistente.\n'
        try:
            p.write_bytes(original + suffix.encode())
            bible.generate(updated_source,self.vault)
            text = p.read_text()
            self.assertIn('[Teste de atualização]',text)
            self.assertTrue(text.endswith(suffix))
            self.assertEqual(text.split(bible.END,1)[1],(original.decode()+suffix).split(bible.END,1)[1])
            bible.validate(updated_source,self.vault)
        finally:
            # O hash da última geração permite reverter a fonte simulada sem tocar nas notas.
            bible.generate(self.data,self.vault)
            p.write_bytes(original)

    def test_duplicate_block_identifier_rejected(self):
        p = self.vault/bible.chapter_path(self.data['books'][0],'1')
        original = p.read_bytes()
        try:
            p.write_bytes(original+b'\nNota com identificador repetido. ^1\n')
            with self.assertRaisesRegex(ValueError,'IDs duplicados'):
                bible.validate(self.data,self.vault)
        finally:
            p.write_bytes(original)

    def test_refuse_modified_text_before_any_write(self):
        p = self.vault/bible.chapter_path(self.data['books'][-1],'22')
        original = p.read_bytes()
        try:
            p.write_bytes(original.replace(b'**1.**',b'**999.**',1))
            before = self.snapshot()
            with self.assertRaises(ValueError):
                bible.generate(self.data,self.vault)
            self.assertEqual(before,self.snapshot())
        finally:
            p.write_bytes(original)

    def test_refuse_missing_markers(self):
        p = self.vault/bible.chapter_path(self.data['books'][0],'1')
        original = p.read_bytes()
        try:
            p.write_bytes(original.replace(bible.END.encode(),b''))
            before = self.snapshot()
            with self.assertRaises(ValueError):
                bible.generate(self.data,self.vault)
            self.assertEqual(before,self.snapshot())
        finally:
            p.write_bytes(original)

    def test_detect_broken_verse_links(self):
        p = self.vault/'10 - Minhas Anotações/Referência inválida.md'
        try:
            p.write_text('[[João 19#^99999]]')
            with self.assertRaisesRegex(ValueError,'Links quebrados'):
                bible.validate(self.data,self.vault)
        finally:
            p.unlink(missing_ok=True)

    def test_future_note_explicit_allowlist(self):
        p = self.vault/'10 - Minhas Anotações/Estudo futuro.md'
        allow = self.vault/'.links-futuros.json'
        try:
            p.write_text('[[Nota planejada]]')
            allow.write_text(json.dumps(['Nota planejada']))
            bible.validate(self.data,self.vault)
        finally:
            p.unlink(missing_ok=True); allow.unlink(missing_ok=True)

    def test_detect_omitted_plan_chapter(self):
        p = self.vault/'11 - Plano de Leitura/Mês 18.md'
        original = p.read_bytes()
        try:
            text = p.read_text()
            p.write_text(re.sub(r'^- \[ \] .*\n','',text,count=1,flags=re.M))
            with self.assertRaisesRegex(ValueError,'Plano omite'):
                bible.validate(self.data,self.vault)
        finally:
            p.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
