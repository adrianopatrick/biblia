import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import bible
import studies


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=bible.load_source(ROOT/'sources')
        cls.tmp=tempfile.TemporaryDirectory()
        cls.vault=Path(cls.tmp.name)/'vault'
        bible.generate(cls.data,cls.vault)
        # Simula as páginas vazias criadas pelo usuário no local original.
        for name in ['Dignidade da pessoa humana','Responsabilidade pela criação']:
            (cls.vault/'10 - Minhas Anotações'/(name+'.md')).touch()
        # Apenas a cópia temporária recebe anotações e progresso para os testes.
        p=cls.vault/bible.chapter_path(cls.data['books'][0],'2')
        text=bible.read(p).replace('status_leitura: nao_iniciado','status_leitura: lido')
        text=text.replace('## Anotações pessoais\n','## Anotações pessoais\n\nTexto pessoal: não alterar.\n')
        p.write_text(text)
        plan=cls.vault/'11 - Plano de Leitura/Mês 01.md'
        plan.write_bytes(plan.read_bytes().replace(b'- [ ]',b'- [x]',1))
        cls.original_chapter=p.read_bytes()
        cls.original_genesis=(cls.vault/bible.chapter_path(cls.data['books'][0],'1')).read_bytes()
        cls.original_plan=plan.read_bytes()
        cls.report=studies.generate(cls.data,cls.vault)

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_coverage_and_links(self):
        r=studies.validate(self.data,self.vault)
        self.assertEqual(r['capitulos_com_estudo_inicial'],1333)
        self.assertEqual(r['links_quebrados'],0)
        self.assertEqual(r['comentarios_editoriais_selecionados'],95)

    def test_personal_annotations_yaml_and_progress_preserved(self):
        p=self.vault/bible.chapter_path(self.data['books'][0],'2')
        text=bible.read(p)
        self.assertIn('Texto pessoal: não alterar.\n',text)
        self.assertIn('status_leitura: lido\n',text)
        a,z=bible.region(text)
        old=self.original_chapter.decode();aa,zz=bible.region(old)
        self.assertEqual(text[a:z],old[aa:zz])
        self.assertEqual((self.vault/'11 - Plano de Leitura/Mês 01.md').read_bytes(),self.original_plan)
        self.assertEqual((self.vault/bible.chapter_path(self.data['books'][0],'1')).read_bytes(),self.original_genesis)

    def test_classification_of_user_pages(self):
        self.assertEqual(self.report['notas_classificadas'],2)
        for name in ['Dignidade da pessoa humana','Responsabilidade pela criação']:
            self.assertFalse((self.vault/'10 - Minhas Anotações'/(name+'.md')).exists())
            p=self.vault/'05 - Doutrina e Sacramentos'/(name+'.md')
            self.assertGreater(len(p.read_text()),250)

    def test_idempotence_and_later_user_edits(self):
        p=self.vault/'05 - Doutrina e Sacramentos/Batismo.md'
        original=p.read_bytes()
        try:
            p.write_bytes(original+'\nMinha reflexão posterior permanece.\n'.encode())
            snapshots={q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()}
            result=studies.generate(self.data,self.vault)
            self.assertEqual(result['arquivos_gravados'],0)
            self.assertEqual(snapshots,{q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()})
        finally:p.write_bytes(original)

    def test_bible_regeneration_preserves_study_and_notes(self):
        p=self.vault/bible.chapter_path(self.data['books'][0],'2')
        old=p.read_bytes()
        bible.generate(self.data,self.vault)
        self.assertEqual(p.read_bytes(),old)
        studies.validate(self.data,self.vault)

    def test_protected_text_stops_all_study_writes(self):
        p=self.vault/bible.chapter_path(self.data['books'][-1],'22')
        old=p.read_bytes()
        try:
            p.write_bytes(old.replace(b'**1.**',b'**999.**',1))
            before={q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()}
            with self.assertRaisesRegex(ValueError,'Bloco bíblico alterado'):
                studies.generate(self.data,self.vault)
            self.assertEqual(before,{q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()})
        finally:p.write_bytes(old)

    def test_catalog_references_are_real(self):
        _,topics,entities,chapters=studies.catalog()
        by_id={b['id']:b for b in self.data['books']}
        for item in topics+entities+list(chapters.values()):
            for ref in item['refs']:
                b,c,v=studies.ref_parts(ref,by_id)
                self.assertTrue(v['t'].strip())
        # Erros de numeração encontrados no modelo do usuário são tratados em nota separada.
        self.assertIn('renovas a face da terra',by_id['PSA']['chapters']['103'][29]['t'])
        self.assertIn('Tu amas tudo',by_id['WIS']['chapters']['11'][24]['t'])


if __name__=='__main__':unittest.main()
