-- Standalone Ashita ImGui skin, shared visual language with TravelPlanner.
local imgui=require('imgui')
local M={}
local C = {
    bg = {0.035,0.043,0.065,0.98}, panel = {0.064,0.075,0.11,1},
    card = {0.089,0.104,0.15,1}, border = {0.17,0.20,0.29,1},
    text = {0.88,0.91,0.97,1}, muted = {0.49,0.55,0.68,1},
    cyan = {0.29,0.83,0.96,1}, violet = {0.62,0.48,1,1},
    green = {0.30,0.86,0.62,1}, gold = {1,0.77,0.36,1},
}
local palette = {
    {'Cyan', {0.29,0.83,0.96,1}}, {'Violet', {0.70,0.60,1,1}},
    {'Coral red', {1,0.46,0.49,1}}, {'Gold', {1,0.77,0.36,1}},
    {'Green', {0.30,0.86,0.62,1}}, {'Sky blue', {0.43,0.70,1,1}},
    {'Rose', {1,0.55,0.78,1}}, {'Silver', {0.79,0.84,0.94,1}},
}
local presets = {
    {'Aurora','Cyan','Violet'}, {'Ember','Coral red','Gold'},
    {'Forest','Green','Gold'}, {'Ocean','Sky blue','Cyan'},
    {'Twilight','Violet','Rose'}, {'Moonlight','Silver','Sky blue'},
}
local function accent(value, fallback)
    for _,entry in ipairs(palette) do if entry[1]==value then return entry[2] end end
    return fallback
end
local function tint(color, amount)
    return {C.card[1]*(1-amount)+color[1]*amount,
        C.card[2]*(1-amount)+color[2]*amount,C.card[3]*(1-amount)+color[3]*amount,1}
end
local function appearance(config, save)
    local selected='Custom'
    for _,p in ipairs(presets) do
        if config.accent_primary==p[2] and config.accent_secondary==p[3] then selected=p[1] end
    end
    imgui.SetNextItemWidth(220)
    if imgui.BeginCombo('Palette',selected) then
        for _,p in ipairs(presets) do
            if imgui.Selectable(p[1]..'##palette',selected==p[1]) then
                config.accent_primary=p[2]; config.accent_secondary=p[3]; save()
            end
        end
        imgui.EndCombo()
    end
    for _,field in ipairs({{'Primary accent','accent_primary'},{'Secondary accent','accent_secondary'}}) do
        imgui.SetNextItemWidth(220)
        if imgui.BeginCombo(field[1],config[field[2]]) then
            for _,entry in ipairs(palette) do
                imgui.PushStyleColor(ImGuiCol_Text,entry[2])
                if imgui.Selectable(entry[1]..'##'..field[2],config[field[2]]==entry[1]) then
                    config[field[2]]=entry[1]; save()
                end
                imgui.PopStyleColor()
            end
            imgui.EndCombo()
        end
    end
    imgui.TextWrapped('Mix any two accents. Colors are tuned for the dark background; access warnings remain gold and completed stops remain green.')
end
local function push_theme()
    local colors = {
        {ImGuiCol_WindowBg,C.bg}, {ImGuiCol_ChildBg,C.panel}, {ImGuiCol_PopupBg,C.panel},
        {ImGuiCol_Text,C.text}, {ImGuiCol_TextDisabled,C.muted}, {ImGuiCol_Border,C.border},
        {ImGuiCol_FrameBg,C.bg}, {ImGuiCol_FrameBgHovered,C.card}, {ImGuiCol_FrameBgActive,C.card},
        {ImGuiCol_Button,C.card}, {ImGuiCol_ButtonHovered,tint(C.cyan,0.20)},
        {ImGuiCol_ButtonActive,tint(C.cyan,0.30)}, {ImGuiCol_CheckMark,C.cyan},
        {ImGuiCol_Header,C.card}, {ImGuiCol_HeaderHovered,tint(C.violet,0.20)},
        {ImGuiCol_HeaderActive,tint(C.violet,0.30)}, {ImGuiCol_Separator,C.border},
        {ImGuiCol_ScrollbarBg,C.panel}, {ImGuiCol_ScrollbarGrab,C.border},
        {ImGuiCol_ScrollbarGrabHovered,C.muted}, {ImGuiCol_ScrollbarGrabActive,C.violet},
    }
    local vars = {
        {ImGuiStyleVar_WindowPadding,{18,16}}, {ImGuiStyleVar_FramePadding,{10,7}},
        {ImGuiStyleVar_ItemSpacing,{8,8}}, {ImGuiStyleVar_WindowRounding,14},
        {ImGuiStyleVar_ChildRounding,10}, {ImGuiStyleVar_FrameRounding,6},
        {ImGuiStyleVar_WindowBorderSize,1}, {ImGuiStyleVar_FrameBorderSize,1},
        {ImGuiStyleVar_ScrollbarSize,9},
    }
    for _, v in ipairs(colors) do imgui.PushStyleColor(v[1],v[2]) end
    for _, v in ipairs(vars) do imgui.PushStyleVar(v[1],v[2]) end
    return #colors, #vars
end


function M.push(config)
    C.cyan=accent(config.accent_primary,{0.29,0.83,0.96,1})
    C.violet=accent(config.accent_secondary,{0.62,0.48,1,1})
    return push_theme()
end
function M.pop(colors,vars) imgui.PopStyleVar(vars);imgui.PopStyleColor(colors) end
local function gradient(width)
    local a,b = imgui.GetCursorScreenPos()
    local x,y = a,b
    if type(a) == 'table' then x,y = a.x or a[1],a.y or a[2] end
    local dl = imgui.GetWindowDrawList()
    for i = 0,39 do
        local t = i/39
        local color = {C.cyan[1]*(1-t)+C.violet[1]*t,C.cyan[2]*(1-t)+C.violet[2]*t,C.cyan[3]*(1-t)+C.violet[3]*t,0.9}
        dl:AddRectFilled({x+i*width/40,y},{x+(i+1)*width/40+1,y+2},imgui.GetColorU32(color))
    end
    imgui.Dummy({0,8})
end
function M.heading(text) imgui.TextColored(C.cyan,text);gradient(300) end
function M.appearance(config,save) appearance(config,save) end
return M
