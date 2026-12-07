"""Exercise the separate Ashita entry point using the existing LuaJIT fixtures."""
from pathlib import Path
import unittest
import test_addon as addon_tests
import test_voice_ui as ui_tests
ROOT=Path(__file__).resolve().parents[1]

@unittest.skipIf(addon_tests.LuaRuntime is None,'Optional developer dependency: lupa')
class PocketAddonTests(unittest.TestCase):
    def test_separate_command_port_and_npc_capture(self):
        fixture=addon_tests.AddonTests();fixture.setUp();lua=fixture.lua
        lua.execute('''handlers.unload(); sent={}
            local old=package.loaded.socket.udp
            package.loaded.socket.udp=function()
                local socket=old();socket.setpeername=function(self,host,port) selected_port=port;return true end
                return socket
            end
        ''')
        lua.execute((ROOT/'addon/XISpeaks/XISpeaks.lua').read_text())
        lua.execute('''handlers.load(); assert(addon.name=='XISpeaks'); assert(selected_port==49152)
            local old={command='/xis test'};handlers.command(old);assert(old.blocked)
            local new={command='/xisp test'};handlers.command(new);assert(new.blocked)
            handlers.text_in({mode=654,message='Halver : Welcome.'})
            assert(sent[#sent]:find('Halver : Welcome.',1,true))
            handlers.text_in({mode=150,message='Zeid : Many threats--not just that one--and glory.'})
            assert(sent[#sent]:find('Many threats, not just that one, and glory.',1,true))
            handlers.text_in({mode=150,message='Zeid : Wh-what? A well-known story -- indeed.'})
            assert(sent[#sent]:find('Wh-what? A well-known story, indeed.',1,true))
            handlers.unload()
        ''')

    def test_pocket_editor_does_not_offer_blends_or_contributions(self):
        fixture=ui_tests.VoiceUITests();fixture.setUp();lua=fixture.lua
        lua.execute("""
            package.preload.voice_theme=function() return {
                push=function() return 0,0 end,pop=function() end,heading=function() end,
                appearance=function() end} end
            local imgui=require('imgui')
            imgui.GetCursorPos=function() return 18,16 end
            imgui.SetCursorPos=function() end
            imgui.GetWindowWidth=function() return 840 end
        """)
        module=lua.execute((ROOT/'addon/XISpeaks/voice_ui.lua').read_text())
        lua.globals().pocket_module=module
        lua.execute("ui=pocket_module.new(function(wire) table.insert(sent,wire) end,function() return now end,'test'); ui.visible=true; ui.minimized=false; ui.voice_loaded=true")
        fixture.load_list()
        before=len(lua.globals().sent)
        lua.execute("clicks['Contribute voices']=true; clicks['Blend two voices']=true; ui:draw(); assert(depth==0)")
        self.assertEqual(len(lua.globals().sent),before)

if __name__=='__main__':unittest.main()
