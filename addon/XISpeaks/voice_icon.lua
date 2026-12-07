-- Managed D3D8 texture; independent of VanaCore and other addons.
local M={}
local texture, attempted
function M.get()
    if texture then
        local ffi=require('ffi')
        return tonumber(ffi.cast('uint32_t',texture))
    end
    if attempted then return nil end
    attempted=true
    local ok=pcall(function()
        local ffi=require('ffi')
        local d3d=require('d3d8')
        local device=d3d.get_device()
        if not device then attempted=false;return end
        local ptr=ffi.new('IDirect3DTexture8*[1]')
        if ffi.C.D3DXCreateTextureFromFileA(device,addon.path..'assets/xispeaks-logo.png',ptr)==0 and ptr[0]~=nil then
            texture=d3d.gc_safe_release(ffi.cast('IDirect3DTexture8*',ptr[0]))
        end
    end)
    if ok and texture then return M.get() end
    return nil
end
return M
