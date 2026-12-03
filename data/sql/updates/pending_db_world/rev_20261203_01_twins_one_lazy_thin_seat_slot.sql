-- One Lazy Thin vehicles carry their seat in SeatID_2 like the vehicles they copy (9530, 9531, 9534-9542): the brother
-- enters seat 1, so with the seat in SeatID_1 he kept sitting on the copied thin seat and no Kul Tiran seat was used.
UPDATE `vehicle_dbc` SET `SeatID_2` = `SeatID_1`, `SeatID_1` = 0
    WHERE `ID` IN (9720, 9721, 9750, 9751, 9752, 9753, 9754, 9755, 9756, 9757, 9758, 9759, 9760, 9761, 9762, 9763,
        9764, 9765, 9766, 9767, 9768, 9769) AND `SeatID_1` = `ID` AND `SeatID_2` <> `ID`;
-- The thin brother on a Kul Tiran's back: eyes about 0.15 above the Kul Tiran's crown (what Stefan saw was seat 9530,
-- Z -0.35, eyes at the Kul Tiran's nose).
UPDATE `vehicleseat_dbc` SET `AttachmentOffsetZ` = -0.05 WHERE `ID` = 9721;
