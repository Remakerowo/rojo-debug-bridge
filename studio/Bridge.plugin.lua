-- Experimental local plugin. Does not run in a published Roblox experience.
-- Paste the generated token only into this widget. It is never saved.
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local toolbar = plugin:CreateToolbar("Debug Bridge")
local toggle = toolbar:CreateButton("Debug Bridge", "Open local debug bridge", "")
local info = DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Right, false, false, 300, 160, 250, 140)
local widget = plugin:CreateDockWidgetPluginGui("RojoDebugBridgeLocal", info)
widget.Title = "Rojo Debug Bridge"

local function element(class, name, y, text)
    local obj = Instance.new(class)
    obj.Name = name
    obj.Size = UDim2.new(1, -16, 0, 30)
    obj.Position = UDim2.fromOffset(8, y)
    obj.Text = text
    obj.Parent = widget
    return obj
end

local tokenBox = element("TextBox", "Token", 8, "")
tokenBox.PlaceholderText = "Receiver token (not saved)"
tokenBox.ClearTextOnFocus = false
local startButton = element("TextButton", "Start", 46, "Start streaming")
local status = element("TextLabel", "Status", 84, "Stopped")
status.TextWrapped = true
local active = false
local generation = 0
local queue = {}
local dropped = 0
local levels = {
    [Enum.MessageType.MessageError] = "error",
    [Enum.MessageType.MessageWarning] = "warning",
    [Enum.MessageType.MessageInfo] = "info",
    [Enum.MessageType.MessageOutput] = "output",
}

local connection = LogService.MessageOut:Connect(function(message, level)
    if not active then return end
    if #queue >= 256 or #message > 8192 then
        dropped += 1
        return
    end
    table.insert(queue, {message = message, level = levels[level] or "output"})
end)

local function stop(reason)
    active = false
    generation += 1
    queue = {}
    startButton.Text = "Start streaming"
    status.Text = reason or "Stopped"
end

startButton.Activated:Connect(function()
    if active then stop() return end
    local token = tokenBox.Text
    if #token < 16 then status.Text = "Paste the receiver token first" return end
    tokenBox.Text = ""
    active = true
    dropped = 0
    generation += 1
    local ownGeneration = generation
    startButton.Text = "Stop streaming"
    status.Text = "Streaming to localhost"
    task.spawn(function()
        while active and generation == ownGeneration do
            task.wait(0.5)
            if not active or generation ~= ownGeneration then return end
            if #queue > 0 then
                local batch = {}
                local bytes = 0
                while #queue > 0 and #batch < 32 do
                    local nextEntry = queue[1]
                    if bytes + #nextEntry.message > 16384 and #batch > 0 then break end
                    bytes += #nextEntry.message
                    table.insert(batch, table.remove(queue, 1))
                end
                local ok, response = pcall(function()
                    return HttpService:RequestAsync({
                        Url = "http://127.0.0.1:32197/logs",
                        Method = "POST",
                        Headers = {["Content-Type"] = "application/json", ["Authorization"] = "Bearer " .. token},
                        Body = HttpService:JSONEncode(batch),
                    })
                end)
                if generation ~= ownGeneration then return end
                if not ok or not response.Success then
                    stop("Receiver unavailable; restart manually")
                    return
                end
            end
            status.Text = "Streaming; dropped: " .. tostring(dropped)
        end
    end)
end)
toggle.Click:Connect(function() widget.Enabled = not widget.Enabled end)
plugin.Unloading:Connect(function() stop() connection:Disconnect() end)
