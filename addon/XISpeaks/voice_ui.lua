local imgui = require('imgui')
local json = require('json')
local M = {}
local theme = require('voice_theme')
local bit = require('bit')

function M.new(send, clock, session, appearance, save_appearance)
    appearance=appearance or function() return {accent_primary="Cyan",accent_secondary="Violet"} end
    save_appearance=save_appearance or function() end
    local ui = {visible=true, minimized=true, tab="NPC voices", rows={}, voices={}, total=0, page=0, search='', filter='all',
        page_size=12, voice_page_size=40, voice_info={}, voice_search='', voice_page=0, voice_total=0, voice_loaded=false, voice_next=0,
        selected=nil, draft=nil, pending=nil, next_refresh=0, serial=0,
        contribution=nil, contribution_message='',
        review=nil, review_enabled=false, review_count=0, next_review=0, review_unsupported=false,
        draft_speed=100, draft_pitch=0, global_speed=100, global_volume=100, global_dirty=false,
        type_tuning={},type_selected='galka',type_speed=90,type_pitch=-2.5,type_dirty=false,
        effects={enabled=true,strength=1,environment='auto'}, effects_dirty=false, zone=0,
        globals={speed=1,volume=1}, pitch_engine='rubberband',
        message='Start the companion, then Refresh.', status='Not connected'}

    function ui:request(payload)
        if self.pending then return false end
        self.serial = self.serial + 1
        local id = session .. '-ui-' .. self.serial
        local wire = 'XISUI\t' .. id .. '\n' .. json.encode(payload)
        self.pending = {id=id, wire=wire, action=payload.action, query=payload, attempts=1, sent=clock()}
        send(wire)
        return true
    end

    function ui:refresh()
        if self:request({action='list', search=self.search, filter=self.filter, page=self.page}) then
            self.next_refresh = clock() + 3
        end
    end

    function ui:open()
        if self.minimized then self.minimized=false;self.visible=true else self.visible = not self.visible end
        if self.visible then self.next_refresh = 0 end
    end

    function ui:receive(wire)
        local id, body = wire:match('^XISUI\t([^\n]+)\n(.*)$')
        if not id then return false end
        if not self.pending or id ~= self.pending.id then return true end
        local ok, result = pcall(json.decode, body)
        if not ok or type(result) ~= 'table' or type(result.ok) ~= 'boolean' then return true end
        local action, query = self.pending.action, self.pending.query
        self.pending = nil
        if action == 'list' and (query.search ~= self.search or query.filter ~= self.filter or query.page ~= self.page) then
            self.next_refresh = 0
            return true -- Search changed in flight: don't show an obsolete page.
        end
        if not result.ok then
            if action:sub(1,13) == 'contribution_' then
                self.contribution_message = result.error == 'Unknown UI action' and
                    'Contributions need companion 0.10.0 or newer. Update and restart it.' or
                    ('Error: ' .. tostring(result.error))
                return true
            end
            if action:sub(1,6) == 'review' and result.error == 'Unknown UI action' then
                self.review_unsupported=true; self.review=nil; self.review_enabled=false
                self.next_review=clock()+30
                return true
            end
            self.message = 'Error: ' .. tostring(result.error); return true
        end
        if result.catalog_revision and result.catalog_revision ~= self.catalog_revision then
            self.catalog_revision=result.catalog_revision;self.voice_loaded=false;self.voice_next=0;self.voice_info={}
        end
        self.status = result.status or 'Connected'
        self.message = (result.error and result.error ~= '') and ('Speech error: ' .. result.error) or ''
        if type(result.review_enabled) == 'boolean' then
            self.review_unsupported=false
            self.review_enabled = result.review_enabled
            self.review = type(result.review) == 'table' and result.review.key and result.review or nil
            self.review_count = result.review_count or 0
        end
        if action == 'contribution_prepare' then
            self.contribution=result.contribution
            self.contribution_message=''
        elseif result.contribution_message then
            self.contribution_message=result.contribution_message
        end
        if action == 'review' and query.decision == 'edit' and type(result.npc) == 'table' then
            self.visible=true; self.minimized=false; self.tab="NPC voices"; self.selected=result.npc; self.draft=result.npc.voice
            if not self.voice_loaded then self.voices=result.voices or self.voices end
            self.draft_speed=math.floor((result.npc.base_speed or 1)*100+0.5)
            self.draft_pitch=math.floor((result.npc.base_pitch or 0)*10+0.5)
            self.search=''; self.filter='all'; self.page=0; self.next_refresh=0
        end
        if type(result.type_tuning)=='table' then
            self.type_tuning=result.type_tuning
            if not self.type_dirty or action=='type_tuning' then
                local values=self.type_tuning[self.type_selected]
                if values then self.type_speed=values[1]*100;self.type_pitch=values[2] end
                self.type_dirty=false
            end
            if action=='type_tuning' then self.next_refresh=0 end
        end
        if type(result.effects)=='table' and (not self.effects_dirty or action=='effects') then self.effects=result.effects;self.effects_dirty=false end
        if type(result.globals) == 'table' then
            self.globals = result.globals
            if not self.global_dirty or action == 'globals' then
                self.global_speed = math.floor(result.globals.speed*100+0.5)
                self.global_volume = math.floor(result.globals.volume*100+0.5)
                self.pitch_engine = result.globals.pitch_engine or 'rubberband'
                self.global_dirty = false
            end
        end
        if action == 'voice_list' and query.random_npc then
            if not query.random_index then
                local count=result.voice_total or 0
                if count < 1 then self.message='No catalog voices available.'; return true end
                local index=math.random(1,count)-1
                self:request({action='voice_list', search='', page=math.floor(index/(result.voice_page_size or 20)),
                    random_npc=query.random_npc, random_index=index, random_revision=result.catalog_revision})
            else
                if query.random_revision ~= result.catalog_revision then
                    self.message='Catalog changed; click Random voice again.'; return true
                end
                local offset=query.random_index-(result.voice_page or 0)*(result.voice_page_size or 20)+1
                local voice=(result.voices or {})[offset]
                if not voice then self.message='Catalog changed; click Random voice again.'; return true end
                self:request({action='edit', key=query.random_npc, edit='voice', value=voice})
            end
            return true
        end
        if action == 'voice_list' then
            if query.search == self.voice_search and query.page == self.voice_page then
                self.voices=result.voices or {}; for key, info in pairs(result.voice_info or {}) do self.voice_info[key]=info end; self.voice_total=result.voice_total or 0; self.voice_page=result.voice_page or 0; self.voice_page_size=result.voice_page_size or 40; self.voice_loaded=true
            else self.voice_loaded=false end
        end
        if action == 'list' and type(result.rows) == 'table' and type(result.voices) == 'table' then
            self.rows = result.rows
            if not self.voice_loaded then self.voices=result.voices; self.voice_total=result.voice_total or #result.voices end
            self.total, self.page = result.total or 0, result.page or 0
            self.page_size=result.page_size or 12
            if self.selected then
                for _, row in ipairs(self.rows) do
                    if row.key == self.selected.key then self.selected = row; break end
                end
            end
        elseif (action == 'edit' or (action == 'review' and (query.decision == 'approve' or query.decision == 'reject'))) and type(result.npc) == 'table' then
            self.selected = result.npc
            self.draft = result.npc.voice
            self.draft_speed = math.floor((result.npc.base_speed or result.npc.speed or 1)*100+0.5)
            self.draft_pitch = math.floor((result.npc.base_pitch or result.npc.pitch or 0)*10+0.5)
            self.message = (action=='review' and query.decision=='reject') and 'Trying another voice. Approve after listening to keep it.' or 'Saved.'
            self.next_refresh = 0
        elseif action=='review' and query.decision=='replay' then
            self.message='Playing the same line again.'
        elseif action == 'preview' then
            self.message = 'Preview queued. First use of a voice may download its assets.'
        elseif action == 'globals' then
            self.message = 'Global audio settings saved. Applies to the next line.'
        end
        return true
    end

    function ui:tick()
        local now = clock()
        if self.pending and now - self.pending.sent >= 0.8 then
            if self.pending.attempts < 3 then
                self.pending.attempts = self.pending.attempts + 1
                self.pending.sent = now
                send(self.pending.wire) -- Same ID: companion replays acknowledgement, not the edit/preview.
            else
                self.pending = nil
                self.status = 'No companion response'
                self.message = 'Start/restart the companion. Refresh to confirm any unacknowledged edit.'
                self.next_refresh = now + 5
                self.next_review = now + 5
            end
        end
        if self.visible and not self.pending and not self.voice_loaded and now >= self.voice_next then
            self:request({action='voice_list',search=self.voice_search,page=self.voice_page}); self.voice_next=now+1
        end
        if self.visible and not self.pending and now >= self.next_refresh then self:refresh() end
        if not self.pending and now >= self.next_review then
            self.next_review=now+(self.review_unsupported and 30 or 1)
            self:request({action='review_poll'})
        end
    end

    function ui:edit(action, value)
        if self.selected and not self.pending then
            self:request({action='edit', key=self.selected.key, edit=action, value=value})
        end
    end

    function ui:draw()
        if not self.visible and not (self.review and self.review_enabled) then return end
        local colors,vars=theme.push(appearance())
        local review = self.review
        if review and self.review_enabled then
            imgui.SetNextWindowSize({470, 220}, ImGuiCond_FirstUseEver)
            -- NoTitleBar is bit 0; retain it even if the host omits the named constant.
            if imgui.Begin('XISpeaks - Review voice', {true}, bit.bor(ImGuiWindowFlags_NoFocusOnAppearing or 0, 1)) then
                theme.heading(review.name)
                imgui.TextDisabled(tostring(self.review_count) .. ' voices awaiting review')
                imgui.TextWrapped(review.voice)
                for i, item in ipairs({{'Play Again','replay'}, {'Reject','reject'}, {'Approve','approve'}, {'Edit voice','edit'}, {'Later','later'}}) do
                    if i > 1 and i ~= 3 then imgui.SameLine() end
                    if imgui.Button(item[1]) and not self.pending then
                        self:request({action='review', key=review.key, fingerprint=review.fingerprint, decision=item[2]})
                    end
                end
                if self.message ~= '' then imgui.TextWrapped(self.message) end
            end
            imgui.End()
        end
        if not self.visible then theme.pop(colors,vars);return end
        if self.minimized then
            -- Use a boolean pointer for Ashita's Begin overload so flags are honored.
            imgui.SetNextWindowSize({80,80},ImGuiCond_Always)
            for _,color in ipairs({ImGuiCol_WindowBg,ImGuiCol_Border,ImGuiCol_Button,ImGuiCol_ButtonHovered,ImGuiCol_ButtonActive}) do
                imgui.PushStyleColor(color,{0,0,0,0})
            end
            imgui.PushStyleVar(ImGuiStyleVar_WindowBorderSize,0)
            imgui.PushStyleVar(ImGuiStyleVar_WindowPadding,{8,8})
            if imgui.Begin('XISpeaks##minimized',{true},bit.bor(ImGuiWindowFlags_NoBackground or 128,ImGuiWindowFlags_NoTitleBar or 0,ImGuiWindowFlags_NoResize or 0,ImGuiWindowFlags_NoScrollbar or 0,ImGuiWindowFlags_NoFocusOnAppearing or 0)) then
                imgui.SetCursorPos({8,8})
                local icon=require('voice_icon').get()
                local clicked
                if icon then clicked=imgui.ImageButton(icon,{64,64},{0,0},{1,1},0,{0,0,0,0},{1,1,1,1})
                else clicked=imgui.Button('XI',{64,64}) end
                if clicked then self.minimized=false end
                if imgui.IsItemHovered() then imgui.SetTooltip('Open XISpeaks. Drag the edge to move.') end
            end
            imgui.End();imgui.PopStyleVar(2);imgui.PopStyleColor(5);theme.pop(colors,vars);return
        end
        imgui.SetNextWindowSize({840, 820}, ImGuiCond_FirstUseEver)
        local open = {self.visible}
        if imgui.Begin('XISpeaks - NPC voices', open, bit.bor(ImGuiWindowFlags_NoFocusOnAppearing or 0,ImGuiWindowFlags_NoTitleBar or 0)) then
            local hx,hy=imgui.GetCursorPos()
            local header=type(hx)=="table" and {hx.x or hx[1],hx.y or hx[2]} or {hx,hy}
            local width=imgui.GetWindowWidth()
            imgui.SetCursorPos({width-82,header[2]})
            if imgui.Button('-##minimize',{28,24}) then self.minimized=true end
            imgui.SameLine()
            if imgui.Button('X##close',{28,24}) then open[1]=false end
            imgui.SetCursorPos(header)
            theme.heading('XISpeaks | '..self.tab)
            imgui.Text('Companion: ' .. self.status)
            for i,label in ipairs({'NPC voices','Audio settings','Appearance'}) do
                if i>1 then imgui.SameLine() end
                if imgui.Selectable(label..'##navigation',self.tab==label,0,{150,28}) then self.tab=label end
            end
            imgui.Separator()
            local effect_names={auto='Automatic by map',inherit='Use map effect',dry='Dry / none',small_room='Small Room',stone_hall='Stone Hall',cave='Cave',ethereal='Ethereal'}
            if imgui.BeginChild('xispeaks_content',{0,-44},false) then
            if self.tab=='Appearance' then
                theme.appearance(appearance(),save_appearance)
                imgui.TextWrapped('Appearance is saved per character and applies to the voice review window too.')
            elseif self.tab=='Audio settings' then
            theme.heading('Playback & NPC types')
            local key=appearance().skip_key or 0x28
            imgui.Text('Skip current speech: '..(key==0 and 'Disabled' or key==0x28 and "Apostrophe (')" or ('Key code '..tostring(key))))
            if imgui.Button(self.binding_skip and 'Press a key (Escape cancels)' or 'Change skip hotkey') then self.binding_skip=true end
            imgui.SameLine()
            if imgui.Button('Disable hotkey') then self.binding_skip=false;appearance().skip_key=0;save_appearance() end
            imgui.SameLine()
            if imgui.Button('Reset hotkey') then self.binding_skip=false;appearance().skip_key=0x28;save_appearance() end
            imgui.TextWrapped('Skips the current line and continues the queue. Ignored while typing. You can also bind /xis skip through Ashita.')
            imgui.TextDisabled('Voice submissions are unavailable in this release.')
            if not self.contribution and self.contribution_message ~= '' then
                imgui.TextWrapped(self.contribution_message)
            end
            local contribution=self.contribution
            if contribution then
                if contribution.count == 0 then
                    imgui.TextWrapped('No new corrections or valid approvals beyond the bundled catalogue yet.')
                else
                    imgui.TextWrapped(('%d NPCs: %d manual corrections, %d automatic approvals.'):format(
                        contribution.count, contribution.manual, contribution.approvals))
                    imgui.TextWrapped('Shares NPC voice settings only. No chat, encounter history, player identity, or global settings. GitHub submissions are public.')
                    imgui.TextWrapped(contribution.attachment and
                        'A JSON file is ready. Drag the selected file into the GitHub issue, then Submit.' or
                        'The issue will contain your contribution. Sign in to GitHub, review, then Submit.')
                    if imgui.Button('Open GitHub submission') and not self.pending then
                        self:request({action='contribution_open',token=contribution.token})
                    end
                    imgui.SameLine()
                    if imgui.Button('Open export folder') and not self.pending then
                        self:request({action='contribution_folder',token=contribution.token})
                    end
                end
                if self.contribution_message ~= '' then imgui.TextWrapped(self.contribution_message) end
                if imgui.Button('Close contribution summary') then self.contribution=nil end
                imgui.Separator()
            end
            if self.pending and self.pending.action ~= 'list' and self.pending.action ~= 'review_poll'
                and clock()-self.pending.sent >= 0.15 then
                imgui.SameLine(); imgui.TextDisabled('Updating...')
            end
            if self.review_unsupported then
                imgui.TextWrapped('Voice review needs companion 0.9.0 or newer. Update and restart the companion; reconnection is automatic.')
            end
            local reviewing = {self.review_enabled}
            if imgui.Checkbox('Review unapproved voices', reviewing) and not self.pending and not self.review_unsupported then
                self:request({action='review_toggle', enabled=reviewing[1]})
            end
            imgui.TextDisabled('Reviews appear after speech, including while this editor is open. Later skips this conversation.')
            local engines = {rubberband='Rubber Band R3 - Higher quality', librosa='Librosa - Faster'}
            imgui.SetNextItemWidth(300)
            if imgui.BeginCombo('Pitch engine', engines[self.pitch_engine]) then
                for _, engine in ipairs({'rubberband','librosa'}) do
                    if imgui.Selectable(engines[engine], engine == self.pitch_engine) then
                        self.pitch_engine=engine; self.global_dirty=true
                    end
                end
                imgui.EndCombo()
            end
            local base, volume = {self.global_speed}, {self.global_volume}
            imgui.SetNextItemWidth(220)
            if imgui.SliderInt('Global speed (%)', base, 50, 200) then self.global_speed=base[1]; self.global_dirty=true end
            imgui.SetNextItemWidth(220)
            if imgui.SliderInt('Voice volume (%)', volume, 0, 300) then self.global_volume=volume[1]; self.global_dirty=true end
            imgui.SameLine()
            if imgui.Button('Apply global audio') and not self.pending then
                self:request({action='globals', speed=self.global_speed/100, volume=self.global_volume/100, pitch_engine=self.pitch_engine})
            end
            imgui.TextDisabled('100% = normal. Boosted peaks are limited. Apply before previewing global changes.')
            if imgui.CollapsingHeader('NPC type pitch / speed') then
                if imgui.BeginCombo('NPC type',self.type_selected) then
                    for _,kind in ipairs({'galka','goblin','child','mithra','tarutaru','elvaan','moogle'}) do
                        if imgui.Selectable(kind,self.type_selected==kind) then
                            self.type_selected=kind;self.type_dirty=false
                            local values=self.type_tuning[kind] or {1,0};self.type_speed=values[1]*100;self.type_pitch=values[2]
                        end
                    end
                    imgui.EndCombo()
                end
                local speed,pitch={self.type_speed},{self.type_pitch}
                if imgui.SliderFloat('Type speed (%)',speed,50,150,'%.1f') then self.type_speed=speed[1];self.type_dirty=true end
                if imgui.SliderFloat('Type pitch (semitones)',pitch,-4,4,'%.1f') then self.type_pitch=math.floor(pitch[1]*10+0.5)/10;self.type_dirty=true end
                if imgui.Button('Save type settings') and not self.pending then self:request({action='type_tuning',name=self.type_selected,speed=self.type_speed/100,pitch=self.type_pitch}) end
                imgui.SameLine()
                if imgui.Button('Reset type defaults') and not self.pending then self:request({action='type_tuning',name=self.type_selected,reset=true}) end
                imgui.TextWrapped('Applies to every NPC with this type enabled, including previews. Multiple types stack. Manual NPC tuning is additional. Random pitch/speed variation is disabled for Pocket.')
            end
            local effect_names={auto='Automatic by map',inherit='Use map effect',dry='Dry / none',small_room='Small Room',stone_hall='Stone Hall',cave='Cave',ethereal='Ethereal'}
            local fx_enabled={self.effects.enabled}
            if imgui.Checkbox('Enable room / NPC effects',fx_enabled) then self.effects.enabled=fx_enabled[1];self.effects_dirty=true end
            local strength={math.floor(self.effects.strength*100+0.5)}
            if imgui.SliderInt('Effects strength (%)',strength,0,100) then self.effects.strength=strength[1]/100;self.effects_dirty=true end
            if imgui.BeginCombo('Environment effect',effect_names[self.effects.environment]) then
                for _,kind in ipairs({'auto','dry','small_room','stone_hall','cave','ethereal'}) do
                    if imgui.Selectable(effect_names[kind],self.effects.environment==kind) then self.effects.environment=kind;self.effects_dirty=true end
                end
                imgui.EndCombo()
            end
            if imgui.Button('Apply effects') and not self.pending then self:request({action='effects',enabled=self.effects.enabled,strength=self.effects.strength,environment=self.effects.environment}) end
            imgui.TextDisabled('Zone '..tostring(self.zone)..'. Unmapped zones are dry. NPC effects override the map.')

            elseif self.tab=='NPC voices' then
            theme.heading('Find an NPC')
            local search = {self.search}
            imgui.SetNextItemWidth(280)
            local cursor = ImGuiCol_InputTextCursor or ImGuiCol_Text
            if cursor then imgui.PushStyleColor(cursor, {1,1,1,1}) end
            local changed = imgui.InputText('Search NPCs', search, 128)
            if cursor then imgui.PopStyleColor() end
            if changed then self.search=search[1]; self.page=0; self.next_refresh=clock()+0.4 end
            imgui.SameLine()
            if imgui.Button('Refresh') then self.next_refresh=0 end
            imgui.SameLine()
            if imgui.Button('Recent NPCs') then
                self.search=''; self.filter='recent'; self.page=0; self.next_refresh=0
            end
            imgui.SetNextItemWidth(220)
            local filters = {all='All NPCs', recent='Recent (24 hours)', manual='Manual overrides', unreviewed='Unreviewed voices'}
            if imgui.BeginCombo('Show', filters[self.filter]) then
                for _, key in ipairs({'all','recent','manual','unreviewed'}) do
                    if imgui.Selectable(filters[key], key == self.filter) then
                        self.filter=key; self.page=0; self.next_refresh=0
                    end
                end
                imgui.EndCombo()
            end
            imgui.Text(('%d NPCs | Page %d'):format(self.total, self.page+1))
            if imgui.BeginChild('npc_list', {0, 160}, true) then
                for _, row in ipairs(self.rows) do
                    local label = row.name .. '  |  ' .. row.voice .. '  |  ' .. row.source
                        .. (row.muted and '  [muted]' or '') .. '###npc-' .. row.key
                    if imgui.Selectable(label, self.selected and self.selected.key == row.key or false) and not self.pending then
                        self.selected=row; self.draft=row.voice
                        self.draft_speed=math.floor((row.base_speed or row.speed or 1)*100+0.5)
                        self.draft_pitch=math.floor((row.base_pitch or row.pitch or 0)*10+0.5)
                    end
                end
                if #self.rows == 0 then imgui.TextWrapped('No matching NPCs yet. Talk to an NPC with speech capture enabled.') end
            end
            imgui.EndChild()
            if imgui.Button('Previous') and self.page > 0 and not self.pending then self.page=self.page-1; self.next_refresh=0 end
            imgui.SameLine()
            if imgui.Button('Next') and (self.page+1)*self.page_size < self.total and not self.pending then self.page=self.page+1; self.next_refresh=0 end
            imgui.Separator()
            local npc = self.selected
            if npc then
                theme.heading(npc.name)
                imgui.TextWrapped('Assigned: ' .. npc.voice .. ' (' .. npc.source .. ')')
                imgui.TextDisabled('Review: ' .. (npc.review_status or 'unreviewed'))
                if npc.review_status == 'unreviewed' and imgui.Button('Approve current voice') and not self.pending then
                    self:request({action='review', key=npc.key, fingerprint=npc.fingerprint, decision='approve'})
                end
                local seen = (npc.last_seen or 0) > 0 and os.date('%Y-%m-%d %H:%M', math.floor(npc.last_seen)) or 'Not encountered yet'
                imgui.TextDisabled('Last heard: ' .. seen)
                if imgui.BeginCombo('NPC effect',effect_names[npc.effect or 'inherit']) then
                    for _,kind in ipairs({'inherit','dry','small_room','stone_hall','cave','ethereal'}) do
                        if imgui.Selectable(effect_names[kind],(npc.effect or 'inherit')==kind) then self:edit('effect',kind) end
                    end
                    imgui.EndCombo()
                end

                for i, preset in ipairs({'goblin','child','galka','mithra','tarutaru','elvaan','moogle'}) do
                    if i > 1 then imgui.SameLine() end
                    local enabled = {npc.presets and npc.presets[preset] or false}
                    local label = preset:sub(1,1):upper() .. preset:sub(2)
                    if imgui.Checkbox(label, enabled) then self:edit('preset', {name=preset, enabled=enabled[1]}) end
                end
                imgui.TextDisabled('Presets save immediately and stack. Manual voices take priority. Reset keeps presets.')
                imgui.SetNextItemWidth(230)
                local labels = {unknown='Unknown / mixed pool', masculine='Masculine voices', feminine='Feminine voices'}
                if imgui.BeginCombo('Automatic voice preference', labels[npc.preference] or 'Unknown') then
                    for _, preference in ipairs({'unknown','masculine','feminine'}) do
                        if imgui.Selectable(labels[preference], preference == npc.preference) then self:edit('preference', preference) end
                    end
                    imgui.EndCombo()
                end
                if npc.assignment_error then imgui.TextWrapped(npc.assignment_error) end
                local current = self.draft or npc.voice
                local w, a, wb, b = current:match('^(0%.%d+)%*([%w_]+) %+ (0%.%d+)%*([%w_]+)$')
                local blending = a ~= nil
                a = a or current
                b = b or (a == 'af_heart' and 'af_bella' or 'af_heart')
                local ratio = math.floor((tonumber(w) or 0.7)*100+0.5)
                local enabled = {blending}
                blending = false
                imgui.TextDisabled('Pocket 18M: stock or volunteer voices')
                local voice_search={self.voice_search}
                imgui.SetNextItemWidth(300)
                if imgui.InputText('Search voices / speaker IDs',voice_search,100) then
                    self.voice_search=voice_search[1];self.voice_page=0;self.voice_loaded=false;self.voice_next=0
                end
                if imgui.Button('Previous voices') and self.voice_page>0 then self.voice_page=self.voice_page-1;self.voice_loaded=false;self.voice_next=0 end
                imgui.SameLine()
                if imgui.Button('Next voices') and (self.voice_page+1)*self.voice_page_size<self.voice_total then self.voice_page=self.voice_page+1;self.voice_loaded=false;self.voice_next=0 end
                imgui.SameLine()
                imgui.Text(('%d matches | page %d'):format(self.voice_total,self.voice_page+1))
                imgui.SetNextItemWidth(400)
                if imgui.BeginCombo('Voice', a) then
                    for _, voice in ipairs(self.voices) do
                        local info=self.voice_info[voice] or {}
                        local gender=info.gender or voice:sub(2,2)
                        local style = gender == 'm' and 'masculine' or (gender == 'f' and 'feminine' or (gender == 'a' and 'androgynous' or 'unclassified'))
                        local accent = (info.accent or voice:sub(1,1)) == 'a' and 'US/Canada' or ((info.accent or voice:sub(1,1)) == 'b' and 'UK/Ireland' or 'other accent')
                        if imgui.Selectable(voice .. (info.label and (' - ' .. info.label) or '') .. ' (' .. accent .. ', ' .. style .. ')', voice == a) then a=voice end
                    end
                    imgui.EndCombo()
                end
                if blending then
                    imgui.SetNextItemWidth(230)
                    if imgui.BeginCombo('Second voice', b) then
                        for _, voice in ipairs(self.voices) do
                            if voice ~= a and imgui.Selectable(voice .. '##blend-second', voice == b) then b=voice end
                        end
                        imgui.EndCombo()
                    end
                    local amount = {ratio}
                    imgui.SetNextItemWidth(230)
                    if imgui.SliderInt('First voice share (%)', amount, 10, 90) then ratio=amount[1] end
                    if a == b then b = a == 'af_heart' and 'af_bella' or 'af_heart' end
                    self.draft = ('%.2f*%s + %.2f*%s'):format(ratio/100,a,(100-ratio)/100,b)
                    imgui.TextDisabled(('Mix: %d%% first / %d%% second. Preview before saving.'):format(ratio,100-ratio))
                else
                    self.draft = a
                end
                local calibration=self.voice_info[self.draft or npc.voice] or {speed=npc.voice_speed or 1,volume=npc.voice_volume or 1}
                imgui.TextDisabled(('Voice calibration: %.0f%% speed / %.0f%% volume'):format(calibration.speed*100,calibration.volume*100))
                local speed, pitch = {self.draft_speed}, {self.draft_pitch/10}
                imgui.SetNextItemWidth(230)
                if imgui.SliderInt('NPC speed (%)', speed, 70, 130) then self.draft_speed=speed[1] end
                imgui.SetNextItemWidth(230)
                if imgui.SliderFloat('Pitch (semitones)', pitch, -4, 4, '%.1f') then
                    self.draft_pitch=math.floor(pitch[1]*10+0.5)
                end
                imgui.Text(('Pitch: %+.1f semitones | Effective speed: %.0f%%'):format(
                    math.max(-4,math.min(4,self.draft_pitch/10+(npc.preset_pitch or 0))), math.max(50,math.min(200,self.globals.speed*self.draft_speed*(npc.preset_speed or 1)))*(calibration.speed or 1)))
                imgui.TextDisabled(('Automatic: %.0f%% speed, %+.1f semitones | Tuning: %s'):format(
                    (npc.auto_speed or 1)*100, npc.auto_pitch or 0, npc.tuning_source or 'automatic'))
                if imgui.Button('Preview voice') and not self.pending then
                    self:request({action='preview', voice=self.draft or npc.voice, speed=self.draft_speed/100, pitch=self.draft_pitch/10, presets=npc.presets,effect=npc.effect or 'inherit',zone=self.zone})
                end
                imgui.SameLine()
                if imgui.Button('Save override') then
                    self:edit('profile', {voice=self.draft or npc.voice, speed=self.draft_speed/100, pitch=self.draft_pitch/10})
                end
                imgui.SameLine()
                if imgui.Button('Reset to automatic') then self:edit('reset') end
                if imgui.Button('Random voice (entire catalog)') and not self.pending then
                    self:request({action='voice_list',search='',page=0,random_npc=npc.key})
                end
                imgui.TextDisabled('Random voice saves immediately, ignoring all automatic-assignment rules.')
                if imgui.Button('Random voice (NPC rules)') and not self.pending then self:edit('random_eligible') end
                imgui.TextDisabled('Uses catalog eligibility and NPC preferences; saves immediately.')
                if imgui.Button('Reset pitch/speed only') then self:edit('reset_tuning') end
                local mute = {npc.muted}
                if imgui.Checkbox('Mute this NPC', mute) then self:edit('mute', mute[1]) end
                imgui.TextWrapped('Preview replaces queued speech. Edits apply to the next line; the current line finishes. Preference affects automatic assignments only.')
            else
                imgui.TextWrapped('Select an NPC above to assign or preview a voice.')
            end
            end -- selected navigation panel
            end -- scrolling content
            imgui.EndChild()
            if self.message ~= '' then imgui.TextWrapped(self.message) end
        end
        imgui.End()
        theme.pop(colors,vars)
        self.visible = open[1]
    end
    return ui
end

return M
