from pathlib import Path
import unittest
from lupa.luajit21 import LuaRuntime
ROOT=Path(__file__).resolve().parents[1]

class SkipHotkeyTests(unittest.TestCase):
    def test_numeric_chat_states_and_rebinding(self):
        lua=LuaRuntime()
        lua.execute("""
            config={skip_key=40};ui={};sent=0;state=0;want=0
            editor=function() return ui end
            settings={save=function() end}
            send=function(command) assert(command=='skip');sent=sent+1 end
            AshitaCore={GetChatManager=function() return {IsInputOpen=function() return state end} end}
            package.preload.imgui=function() return {GetIO=function() return {WantTextInput=want} end} end
            ashita={events={register=function(_,_,fn) handler=fn end}}
        """)
        code=(ROOT/'addon/XISpeaks/XISpeaks.lua').read_text(encoding='utf-8')
        lua.execute(code[code.index('local skip_held = {}'):code.index("settings.register('settings'")])
        lua.execute("""
            handler({key=40,down=true});handler({key=40,down=true});assert(sent==1)
            for _,value in ipairs({1,17,true}) do
                handler({key=40,down=false});state=value
                handler({key=40,down=true});assert(sent==1)
            end
            state=0;want=true;handler({key=40,down=false});handler({key=40,down=true});assert(sent==1)
            want=false;handler({key=40,down=false});handler({key=40,down=true});assert(sent==2)
            ui.binding_skip=true;handler({key=59,down=true});assert(config.skip_key==59)
            handler({key=59,down=false});handler({key=59,down=true});assert(sent==3)
        """)

    def test_one_hotkey_section(self):
        code=(ROOT/'addon/XISpeaks/voice_ui.lua').read_text(encoding='utf-8')
        self.assertEqual(code.count("Skip current speech:"),1)
