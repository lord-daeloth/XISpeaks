"""Offline casting desk for XISpeaks NPC voices."""
import copy
import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from tkinter.scrolledtext import ScrolledText
import webbrowser
import winsound
from engine import Director,FALLBACK,PRESETS,PREFERENCES

class App:
    def __init__(self,root,director):
        self.root=root;self.d=director;self.key=None;self.snap=None;self.history=[];self.heard=None
        self.events=queue.Queue();self.cancel=threading.Event();self.busy=False;self.closing=False
        from engine import DEFAULT_COMPANION
        target='LIVE' if self.d.folder==DEFAULT_COMPANION.resolve() else 'ALTERNATE / TEST'
        root.title(f'XISpeaks — NPC Voice Director [{target}]');root.geometry('1350x930');root.minsize(1080,760)
        self.status=tk.StringVar(value='Choose an NPC. Auditions do not change saved assignments.')
        ttk.Label(root,text='NPC Voice Director',font=('Segoe UI',20,'bold')).pack(anchor='w',padx=14,pady=(10,0))
        ttk.Label(root,text=f'{target} database: {self.d.db_path}',wraplength=1300).pack(anchor='w',padx=14,pady=3)
        ttk.Label(root,text='Save override / Approve automatic apply immediately to this database. Export makes a separate copy. References contain spoilers.').pack(anchor='w',padx=14,pady=3)
        pane=ttk.Panedwindow(root,orient='horizontal');pane.pack(fill='both',expand=True,padx=12)
        left=ttk.Frame(pane,width=350);right=ttk.Frame(pane);pane.add(left,weight=1);pane.add(right,weight=3)
        self.search=tk.StringVar();ttk.Entry(left,textvariable=self.search).pack(fill='x')
        self.scope=tk.StringVar(value='Major NPCs');self.story=tk.StringVar(value='All stories');self.race=tk.StringVar(value='All races');self.state=tk.StringVar(value='All statuses');self.gender=tk.StringVar(value='All preferences')
        stories=sorted({r['story'] for r in self.d.references.values()});races=sorted({r['race'] for r in self.d.references.values()})
        for var,values in ((self.scope,['Major NPCs','All known NPCs']),(self.story,['All stories']+stories),(self.race,['All races']+races),(self.state,['All statuses','Unreviewed','Manual','Approved']),(self.gender,['All preferences',*PREFERENCES])):
            ttk.Combobox(left,textvariable=var,values=values,state='readonly').pack(fill='x',pady=2)
        self.tree=ttk.Treeview(left,columns=('status',),show='tree headings',selectmode='browse');self.tree.heading('#0',text='NPC');self.tree.heading('status',text='Voice');self.tree.column('#0',width=190);self.tree.column('status',width=85)
        self.tree.pack(fill='both',expand=True);self.tree.bind('<<TreeviewSelect>>',self.select)
        self.count=tk.StringVar();ttk.Label(left,textvariable=self.count).pack(anchor='w')
        ttk.Button(left,text='Refresh / reload selected NPC',command=self.reload).pack(fill='x',pady=4)
        ttk.Button(left,text='Import labelled dialogue (.txt)',command=self.import_dialogue).pack(fill='x',pady=2)
        ttk.Button(left,text='Export saved casting profiles',command=self.export).pack(fill='x',pady=2)
        self.title=tk.StringVar(value='Select an NPC');ttk.Label(right,textvariable=self.title,font=('Segoe UI',16,'bold')).pack(anchor='w')
        self.summary=tk.StringVar();ttk.Label(right,textvariable=self.summary,wraplength=850).pack(anchor='w',pady=4)
        tabs=ttk.Notebook(right);tabs.pack(fill='both',expand=True)
        casting=ttk.Frame(tabs,padding=10);reference=ttk.Frame(tabs,padding=10);tabs.add(casting,text='Casting & audition');tabs.add(reference,text='Character reference / sources')
        self.reference=ScrolledText(reference,wrap='word',height=20);self.reference.pack(fill='both',expand=True)
        ttk.Button(reference,text='Open reference source',command=self.open_source).pack(anchor='w',pady=5)
        voiceframe=ttk.LabelFrame(casting,text='Voice candidate — unsaved until Save override',padding=8);voiceframe.pack(fill='x')
        self.voice_search=tk.StringVar();ttk.Entry(voiceframe,textvariable=self.voice_search).pack(fill='x')
        self.voice=tk.StringVar();self.voicebox=ttk.Combobox(voiceframe,textvariable=self.voice,values=sorted(self.d.catalog));self.voicebox.pack(fill='x',pady=3)
        self.voice_label=tk.StringVar();ttk.Label(voiceframe,textvariable=self.voice_label,wraplength=800).pack(anchor='w')
        row=ttk.Frame(voiceframe);row.pack(fill='x',pady=4)
        for text,command in [('Random eligible',lambda:self.random(True)),('Random any',lambda:self.random(False)),('Previous candidate',self.previous)]:ttk.Button(row,text=text,command=command).pack(side='left',padx=2)
        self.speed=tk.StringVar(value='100');self.pitch=tk.StringVar(value='0');self.volume=tk.StringVar(value='100');self.preference=tk.StringVar(value='unknown');self.effect=tk.StringVar(value='inherit');self.muted=tk.BooleanVar()
        tune=ttk.LabelFrame(casting,text='NPC tuning (added to race/type settings)',padding=8);tune.pack(fill='x',pady=6)
        for i,(label,var,lo,hi,step) in enumerate([('Base speed %',self.speed,70,130,1),('Base pitch',self.pitch,-4,4,.1),('NPC volume %',self.volume,0,300,5)]):
            ttk.Label(tune,text=label).grid(row=0,column=i*2,padx=3);ttk.Spinbox(tune,textvariable=var,from_=lo,to=hi,increment=step,width=7).grid(row=0,column=i*2+1)
        ttk.Label(tune,text='Preference').grid(row=1,column=0,pady=5);ttk.Combobox(tune,textvariable=self.preference,values=PREFERENCES,state='readonly',width=12).grid(row=1,column=1,columnspan=2)
        from environment_effects import PRESETS as EFFECTS
        ttk.Label(tune,text='Reverb').grid(row=1,column=3);ttk.Combobox(tune,textvariable=self.effect,values=['inherit']+list(EFFECTS),state='readonly',width=14).grid(row=1,column=4,columnspan=2)
        flags=ttk.Frame(tune);flags.grid(row=2,column=0,columnspan=6,sticky='w');self.presets={}
        for name in PRESETS:
            var=tk.BooleanVar();self.presets[name]=var;ttk.Checkbutton(flags,text=name.title(),variable=var).pack(side='left')
        ttk.Checkbutton(tune,text='Mute NPC in game (audition still plays)',variable=self.muted).grid(row=3,column=0,columnspan=4,sticky='w')
        ttk.Button(tune,text='Use reference race / gender',command=self.use_reference).grid(row=3,column=4,columnspan=2)
        self.effective=tk.StringVar();ttk.Label(casting,textvariable=self.effective,wraplength=830).pack(anchor='w')
        self.sample=tk.StringVar();self.samples=ttk.Combobox(casting,textvariable=self.sample,state='readonly');self.samples.pack(fill='x',pady=(8,2));self.samples.bind('<<ComboboxSelected>>',self.choose_sample)
        self.sample_source=tk.StringVar(value='Generic audition text — not NPC dialogue');ttk.Label(casting,textvariable=self.sample_source,wraplength=800).pack(anchor='w')
        self.text=ScrolledText(casting,height=4,wrap='word');self.text.pack(fill='both',expand=True,pady=3)
        controls=ttk.Frame(casting);controls.pack(fill='x',pady=5)
        for text,command in [('Play automatic',lambda:self.play('automatic')),('Play saved',lambda:self.play('current')),('Play candidate',lambda:self.play('draft')),('Stop',self.stop)]:ttk.Button(controls,text=text,command=command).pack(side='left',padx=2)
        ttk.Label(casting,text='Fixed seed 42. Includes live global speed/volume and NPC effects; inherited map effect uses no zone.').pack(anchor='w')
        ttk.Label(casting,text='Casting notes (your direction, separate from sourced character facts)').pack(anchor='w',pady=(7,0))
        self.notes=ScrolledText(casting,height=2,wrap='word');self.notes.pack(fill='x')
        actions=ttk.Frame(casting);actions.pack(fill='x',pady=7)
        for text,command in [('Save override',self.save),('Approve automatic',self.approve),('Reset to automatic',self.reset),('Save notes / text',self.save_notes)]:ttk.Button(actions,text=text,command=command).pack(side='left',padx=2)
        ttk.Label(root,textvariable=self.status,wraplength=1300).pack(anchor='w',padx=14,pady=8)
        for var in (self.search,self.scope,self.story,self.race,self.state,self.gender):var.trace_add('write',lambda *_:self.refresh_list())
        self.voice_search.trace_add('write',lambda *_:self.filter_voices())
        for var in (self.voice,self.speed,self.pitch,self.volume,*self.presets.values()):var.trace_add('write',lambda *_:self.update_effective())
        root.protocol('WM_DELETE_WINDOW',self.close);root.after(100,self.poll);self.refresh_list()

    def reference_text(self,ref,key):
        if not ref:
            item=self.d.associations.get(key,{})
            return 'Biography not researched yet.\n\nCatalog classification: '+item.get('status','Unknown')+'\n\nKnown zones:\n'+', '.join(sorted({e['zone'] for e in item.get('entities',[])}))
        return '\n\n'.join([ref['name']+' — '+ref['story'],ref['description'],'Race: '+ref['race']+'\nVoice preference: '+ref['preference'],ref.get('identity_note','Names are assigned independently; shared names across zones cannot yet be distinguished.'),'Editorial casting direction (editable in Casting tab):\n'+ref['direction'],'Evidence: '+ref['metadata_source'],'Known zones from game model catalog:\n'+', '.join(ref['zones']),'Sources:\n'+'\n'.join(ref['sources']),'Dialogue samples: '+str(len(ref['samples']))+'; each sample has its own source.'])

    def error(self,error):messagebox.showerror('NPC Voice Director',str(error),parent=self.root)
    def refresh_list(self):
        names=self.d.names();saved={r['key']:r for r in self.d.registry.db.execute('SELECT * FROM npcs')}
        selected=self.key;self.tree.delete(*self.tree.get_children());matches=[];q=self.search.get().casefold()
        for key,name in sorted(names.items(),key=lambda item:item[1].casefold()):
            ref=self.d.references.get(key,{})
            if self.scope.get()=='Major NPCs' and not ref:continue
            if self.story.get()!='All stories' and ref.get('story')!=self.story.get():continue
            if self.race.get()!='All races' and ref.get('race')!=self.race.get():continue
            pref=saved[key]['preference'] if key in saved else ref.get('preference','unknown')
            if self.gender.get()!='All preferences' and pref!=self.gender.get():continue
            if q not in (' '.join([name,ref.get('description',''),*ref.get('aliases',[])])).casefold():continue
            status=self.d.registry.public(saved[key])['review_status'].title() if key in saved else 'Unreviewed'
            if self.state.get()!='All statuses' and self.state.get()!=status:continue
            matches.append((key,name,status))
        for key,name,status in matches[:500]:self.tree.insert('', 'end',iid=key,text=name,values=(status,))
        self.count.set(f'{len(matches)} NPCs'+(' — showing first 500; narrow search' if len(matches)>500 else ''))
        if selected and self.tree.exists(selected):self.tree.selection_set(selected)

    def draft(self):
        return dict(voice=self.voice.get(),speed=float(self.speed.get())/100,pitch=float(self.pitch.get()),volume=float(self.volume.get())/100,preference=self.preference.get(),effect=self.effect.get(),presets={k:v.get() for k,v in self.presets.items()},muted=self.muted.get())
    def set_draft(self,draft):
        self.voice.set(draft['voice']);self.speed.set(f"{draft['speed']*100:g}");self.pitch.set(f"{draft['pitch']:g}");self.volume.set(f"{draft['volume']*100:g}");self.preference.set(draft['preference']);self.effect.set(draft['effect']);self.muted.set(draft['muted'])
        for name,var in self.presets.items():var.set(draft['presets'].get(name,False))
    def dirty(self):
        if not self.snap:return False
        try:return self.draft()!=self.snap['draft']
        except ValueError:return True
    def select(self,event=None):
        selection=self.tree.selection()
        if not selection or selection[0]==self.key:return
        if self.dirty() and not messagebox.askyesno('Unsaved candidate','Discard unsaved voice candidate?',parent=self.root):
            if self.key and self.tree.exists(self.key):self.tree.selection_set(self.key)
            return
        self.load(selection[0])
    def load(self,key):
        self.stop();self.key=key;self.snap=self.d.snapshot(key);self.history=[];self.heard=None
        ref=self.d.references.get(key,{})
        self.title.set(self.snap['current']['name']);self.summary.set(f"{ref.get('race','Reference not researched')} · {ref.get('gender','Unknown')} · {ref.get('story','Full NPC catalog')}\n{ref.get('description','No character biography yet. Existing assignment metadata remains available.')}")
        self.reference.configure(state='normal');self.reference.delete('1.0','end');self.reference.insert('1.0',self.reference_text(ref,key));self.reference.configure(state='disabled')
        self.set_draft(self.snap['draft'])
        samples=self.d.samples(key);self.samples['values']=['Generic reference sentence']+[f"{i+1}. {r['text'][:85]}" for i,r in enumerate(samples)];self.samples.current(0)
        notes=self.d.notes.get(key,{})
        self.text.delete('1.0','end');self.text.insert('1.0',notes.get('audition',samples[0]['text'] if samples else FALLBACK))
        self.sample_source.set(samples[0]['source'] if samples and 'audition' not in notes else 'Saved/custom text or generic reference — verify speaker')
        if samples and 'audition' not in notes:self.samples.current(1)
        self.notes.delete('1.0','end');self.notes.insert('1.0',notes.get('direction',ref.get('direction','')))
        self.status.set(f"Saved: {self.snap['current']['voice']} ({self.snap['current']['review_status']}). Automatic: {self.snap['automatic']['voice']}")
    def reload(self):
        if self.dirty() and not messagebox.askyesno('Reload','Discard unsaved candidate?',parent=self.root):return
        if self.key:self.load(self.key)
        self.refresh_list()
    def filter_voices(self):
        q=self.voice_search.get().casefold();self.voicebox['values']=[k for k,v in sorted(self.d.catalog.items()) if q in (k+' '+v['label']).casefold()]
    def update_effective(self):
        if not hasattr(self,'effective'):return
        try:
            draft=self.draft();p=self.d.profile(draft);v=self.d.catalog.get(p['voice'],{})
            self.voice_label.set(f"{v.get('label','')} · {v.get('gender','')} · accent {v.get('accent','')} · catalog gain {v.get('volume',1)*100:.0f}%")
            self.effective.set(f"With NPC types: speed {p['speed']*100:.0f}%, pitch {p['pitch']:+.1f}; catalog calibration and global settings also apply.")
        except (ValueError,KeyError):self.effective.set('Select a voice and enter valid tuning values.')
    def random(self,eligible):
        if not self.key:return
        try:self.history.append(copy.deepcopy(self.draft()));self.voice.set(self.d.random_voice(self.draft(),eligible));self.status.set('Random candidate selected; Play candidate to hear it. Nothing saved.')
        except Exception as e:self.error(e)
    def previous(self):
        if self.history:self.set_draft(self.history.pop())
    def use_reference(self):
        ref=self.d.references.get(self.key,{})
        if not ref:self.error('No researched reference for this NPC');return
        self.preference.set(ref.get('preference','unknown'))
        for name,var in self.presets.items():var.set(name in ref.get('presets',[]))
        self.status.set('Reference flags copied to candidate. Save override applies them; existing settings are unchanged.')
    def choose_sample(self,event=None):
        index=self.samples.current()-1;sample=self.d.samples(self.key)[index] if index>=0 else {'text':FALLBACK,'source':'Generic reference sentence — not NPC dialogue'}
        self.text.delete('1.0','end');self.text.insert('1.0',sample['text']);self.sample_source.set(sample['source'])
    def play(self,mode):
        if not self.key:return
        if self.busy:self.status.set('Rendering is in progress. Stop it before starting another audition.');return
        try:
            profile=self.d.profile(self.draft()) if mode=='draft' else copy.deepcopy(self.snap[mode])
            text=self.text.get('1.0','end').strip();key=self.key;version=self.snap['version']
            if not text or len(text)>2000:raise ValueError('Use 1–2000 characters of audition text')
            self.stop();self.cancel=threading.Event();cancel=self.cancel;self.busy=True;self.status.set('Rendering audition… first preview loads the model.')
            def work():
                try:self.events.put(('audio',key,mode,version,self.d.render(key,profile,text,cancel.is_set),cancel))
                except Exception as e:self.events.put(('error',str(e)))
            threading.Thread(target=work,daemon=True).start()
        except Exception as e:self.error(e)
    def poll(self):
        try:
            while True:
                event=self.events.get_nowait();self.busy=False
                if event[0]=='error':self.status.set('Audition failed: '+event[1]);continue
                _,key,mode,version,result,cancel=event
                if result and not cancel.is_set() and key==self.key:
                    path,metrics=result;winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC)
                    self.heard=(key,version,mode)
                    self.status.set(f"Playing {mode}: {metrics['seconds']:.2f}s · RMS {metrics['rms_dbfs']:.2f} dBFS · fixed seed 42")
        except queue.Empty:pass
        if self.closing and not self.busy:self.d.close();self.root.destroy();return
        self.root.after(100,self.poll)
    def stop(self):self.cancel.set();winsound.PlaySound(None,0)
    def save(self):
        if not self.key:return
        try:self.d.save(self.key,self.snap['version'],self.draft());self.load(self.key);self.refresh_list();self.status.set(f'Override saved to {self.d.db_path}')
        except Exception as e:self.error(e)
    def approve(self):
        if not self.key:return
        if self.heard!=(self.key,self.snap['version'],'automatic'):self.error('Play automatic first. Approval locks the automatic voice you auditioned.');return
        if self.dirty() and not messagebox.askyesno('Approve automatic','Discard the candidate edits and approve the automatic voice?',parent=self.root):return
        try:
            auto=self.snap['automatic'];draft=dict(self.snap['draft'],voice=auto['voice'],speed=auto['base_speed'],pitch=auto['base_pitch'],volume=1.,effect='inherit')
            self.d.save(self.key,self.snap['version'],draft,'approve');self.load(self.key);self.refresh_list();self.status.set('Automatic voice approved and locked.')
        except Exception as e:self.error(e)
    def reset(self):
        if not self.key or not messagebox.askyesno('Reset voice','Remove saved voice, pitch/speed/volume, reverb override and approval? Race/type flags are kept.',parent=self.root):return
        try:self.d.save(self.key,self.snap['version'],self.snap['draft'],'reset');self.load(self.key);self.refresh_list()
        except Exception as e:self.error(e)
    def save_notes(self):
        if self.key:self.d.save_notes(self.key,self.notes.get('1.0','end').strip(),self.text.get('1.0','end').strip());self.status.set('Casting notes and audition text saved locally.')
    def import_dialogue(self):
        path=filedialog.askopenfilename(filetypes=[('Labelled transcript','*.txt *.log')])
        if path:
            try:count=self.d.import_dialogue(path);self.status.set(f'Imported {count} distinct speaker-labelled lines. Reload the NPC to see samples.')
            except Exception as e:self.error(e)
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.json',initialfile='npc-casting-profiles.json')
        if path:
            try:self.status.set(f'Exported {self.d.export(path)} saved manual/approved profiles.')
            except Exception as e:self.error(e)
    def open_source(self):
        sources=self.d.references.get(self.key,{}).get('sources',[])
        if sources:webbrowser.open(sources[0])
    def close(self):
        if self.dirty() and not messagebox.askyesno('Close','Discard unsaved voice candidate?',parent=self.root):return
        self.stop();self.closing=True;self.status.set('Finishing cancelled render…')

if __name__=='__main__':
    import argparse
    from engine import DEFAULT_COMPANION
    parser=argparse.ArgumentParser();parser.add_argument('--companion',type=Path,default=DEFAULT_COMPANION);args=parser.parse_args()
    root=tk.Tk()
    try:app=App(root,Director(args.companion));root.mainloop()
    except Exception as e:messagebox.showerror('NPC Voice Director',str(e));root.destroy();raise
