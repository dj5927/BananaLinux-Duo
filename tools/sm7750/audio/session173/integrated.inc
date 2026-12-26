        from session import serve, start as start_async
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        entered, resume = Event(), Event()
        holding=self.root/'holding'
        holding.mkdir()
        for item in self.directory.iterdir():
            item.rename(holding/item.name)
        # Keep the synthetic descriptors of the inherited fixture out of the test.
        # This fixture's control fd is a named pipe. The actual broker opens a new one.
        expected={'controlC2','pcmC2D0p','pcmC2D1p'}
        created=[]
        removed=[]
        class FakeNodes:
            def __init__(fake,path):
                self.assertEqual(path,self.directory)
            def __enter__(fake):
                self.assertEqual(list(self.directory.iterdir()),[])
                return fake
            def __exit__(fake,*args):pass
            def create(fake,name,dev):
                self.assertIn(name,expected)
                p=self.directory/name
                (holding/name).rename(p)
                created.append(name)
                st=os.lstat(p)
                self.assertEqual(st.st_rdev,dev)
                st.st_mode|=0o600
                return st
            def remove(fake,name,ident):
                self.assertTrue(all(c.poll() is not None for c in children))
                p=self.directory/name
                self.assertEqual(inspect(p).st_ino,ident[1])
                p.rename(holding/name)
                removed.append(name)
        def inspect(p):
            st=os.lstat(p)
            if p!=self.directory:st.st_mode|=0o600
            return st
        original=plan.discover
        calls=[]
        def delayed(*args):
            calls.append(1)
            if len(calls)==1:
                entered.set()
                self.assertTrue(resume.wait(5))
            if len(calls)<=3:
                self.assertFalse(children)
                self.assertFalse(created)
                raise FileNotFoundError
            return original(*args)
        with patch.object(sp,'Popen',track),patch.object(plan,'discover',delayed):
            with ThreadPoolExecutor(max_workers=1) as executor:
                future=start_async(executor,restart,broker,plan,route,library,self.root,self.profile,
                                   acquire,nodes=FakeNodes,inspect=inspect)
                try:
                    self.assertTrue(entered.wait(5))
                    self.assertFalse(future.done())
                    self.assertFalse(children or created)
                finally:
                    resume.set()
                result=future.result(timeout=75)
        self.assertEqual(set(created),expected)
        self.assertEqual(len(created),3)
        self.assertEqual(removed,created[::-1])
        self.assertEqual(list(self.directory.iterdir()),[])
        print('PASS delayed discovery, playback only, reverse cleanup after final server',flush=True)

        created.clear()
        removed.clear()
        def failed_acquire(gen):
            self.assertEqual(set(created),expected)
            raise OSError('injected startup')
        with self.assertRaisesRegex(OSError,'injected startup'):
            serve(restart,broker,plan,route,library,self.root,self.profile,failed_acquire,
                  nodes=FakeNodes,inspect=inspect)
        self.assertEqual(len(created),3)
        self.assertEqual(removed,created[::-1])
        self.assertEqual(list(self.directory.iterdir()),[])
        print('PASS asynchronous discovery and failed acquisition cleanup',flush=True)
