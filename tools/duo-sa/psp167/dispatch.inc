    if (message==static_cast<UIMessage>(0x16701)) {
        if (!value || !*value || screenManager()->topScreen()!=this || bootPending_ ||
            !PSP_IsInited() || PSP_HasBootRequest() || GetUIState()!=UISTATE_INGAME) return;
        if (value[0]=='T' && !value[1]) {
            ProcessVKey(VIRTKEY_FASTFORWARD,!PSP_CoreParameter().fastForward);
            bananaFast167.store(PSP_CoreParameter().fastForward);
        } else if ((value[0]=='S'||value[0]=='L') && value[1]>='1' && value[1]<='5' && !value[2]) {
            const int old=g_Config.iCurrentStateSlot;
            g_Config.iCurrentStateSlot=value[1]-'1';
            ProcessVKey(value[0]=='S'?VIRTKEY_SAVE_STATE:VIRTKEY_LOAD_STATE,true);
            g_Config.iCurrentStateSlot=old;
        }
        return;
    }
