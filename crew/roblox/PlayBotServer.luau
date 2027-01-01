-- Listens for server errors while the play bot runs. Run it in Server right after the playtest starts.
local Log = game:GetService("LogService")
local lines = {}
workspace:SetAttribute("PlayBotServer", "")
Log.MessageOut:Connect(function(text, kind)
	if kind == Enum.MessageType.MessageError and #lines < 20 and not table.find(lines, string.sub(text, 1, 200)) then
		table.insert(lines, (string.gsub(string.sub(text, 1, 200), "\n", " ")))
		workspace:SetAttribute("PlayBotServer", table.concat(lines, "\n"))
	end
end)
return "Listening for server errors. Now start the bot in Client."
