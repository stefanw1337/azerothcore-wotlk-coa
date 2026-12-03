-- One Lazy Thin: the Kul Tiran brother on a thin carrier's back sits 0.35 further forward and 0.17 higher, against
-- the carrier's back instead of behind him (set live by Stefan with .subclass twin seat 9720 -0.40 0 -0.55).
UPDATE `vehicleseat_dbc` SET `AttachmentOffsetX` = -0.40, `AttachmentOffsetY` = 0, `AttachmentOffsetZ` = -0.55
    WHERE `ID` = 9720;
