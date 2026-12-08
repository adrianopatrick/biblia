from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import bible
import deepen


class DeepenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=bible.load_source(ROOT/'sources')
        cls.temp=tempfile.TemporaryDirectory()
        cls.vault=Path(cls.temp.name)/'vault'
        shutil.copytree(ROOT/'vault',cls.vault)
        cls.book=cls.data['books'][0]
        # Somente cópia temporária: novos campos e uma reflexão independente.
        p=cls.vault/bible.chapter_path(cls.book,'3')
        old=bible.read(p).replace('categoria: biblia','categoria: biblia\nminha_propriedade: intocavel')
        old+='\n## Reflexão particular\n\nMinha anotação posterior deve permanecer.\n- [x] Minha questão concluída.\n'
        p.write_text(old)
        cls.before={p:p.read_bytes() for p in cls.vault.rglob('*') if p.is_file()}
        cls.report=deepen.apply(cls.data,cls.vault)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_genesis_one_and_two_untouched(self):
        for c in ['1','2']:
            p=self.vault/bible.chapter_path(self.book,c)
            self.assertEqual(p.read_bytes(),self.before[p])

    def test_all_original_content_is_recoverable_exactly(self):
        material=deepen.load_material()
        for c,sections in material.items():
            p=self.vault/bible.chapter_path(self.book,str(c));actual=bible.read(p)
            # Nas cópias que já vierem aprofundadas, a inserção é nula.
            original=self.before[p].decode()
            if deepen.MARK in original:
                self.assertEqual(actual,original)
                continue
            for body in sections.values():
                addition='\n\n### Aprofundamento de Gênesis — redação editorial\n\n'+body.strip()+'\n\n'
                self.assertIn(addition,actual)
                actual=actual.replace(addition,'',1)
            actual=actual.removesuffix('\n'+deepen.MARK+'\n')
            self.assertEqual(actual,original)

    def test_coverage_biblical_text_and_links(self):
        result=deepen.validate(self.data,self.vault)
        self.assertEqual(result['capitulos_aprofundados'],48)
        self.assertEqual(result['links_quebrados'],0)
        self.assertEqual(result['versiculos'],35816)

    def test_other_books_and_reading_progress_untouched(self):
        genesis=bible.book_dir(self.book).as_posix()+'/'
        permitted={self.vault/Path(p) for p in deepen.SUPPORT}
        permitted|={self.vault/'07 - Patrística/Índice.md',self.vault/'08 - História da Salvação/Estudo de Gênesis.md'}
        for p,raw in self.before.items():
            if p.relative_to(self.vault).as_posix().startswith(genesis) or p in permitted:continue
            self.assertEqual(p.read_bytes(),raw,str(p))

    def test_idempotence_preserves_later_edits(self):
        p=self.vault/bible.chapter_path(self.book,'4');raw=p.read_bytes()
        try:
            p.write_bytes(raw+'\nMinha leitura depois do aprofundamento.\n'.encode())
            snapshots={q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()}
            self.assertEqual(deepen.apply(self.data,self.vault)['arquivos_gravados'],0)
            self.assertEqual(snapshots,{q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()})
        finally:p.write_bytes(raw)

    def test_modified_scripture_stops_all_writes(self):
        p=self.vault/bible.chapter_path(self.book,'50');raw=p.read_bytes()
        try:
            p.write_bytes(raw.replace(b'**1.**',b'**999.**',1))
            snapshots={q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()}
            with self.assertRaisesRegex(ValueError,'Bloco bíblico alterado'):
                deepen.apply(self.data,self.vault)
            self.assertEqual(snapshots,{q:q.read_bytes() for q in self.vault.rglob('*') if q.is_file()})
        finally:p.write_bytes(raw)

    def test_biblical_regeneration_keeps_deep_studies(self):
        paths=[self.vault/bible.chapter_path(self.book,str(c)) for c in range(1,51)]
        before={p:p.read_bytes() for p in paths}
        report=self.vault/'11 - Plano de Leitura/Progresso.md'
        old_report=report.read_bytes()
        try:
            bible.generate(self.data,self.vault)
            self.assertEqual(before,{p:p.read_bytes() for p in paths})
        finally:
            # A regeneração atualiza legitimamente o relatório; isolar o efeito deste teste.
            report.write_bytes(old_report)


if __name__=='__main__':unittest.main()
