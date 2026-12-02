-- One Lazy Thin's Kul Tiran keeps the Twin's own hair and beard: display 977603 shows kultirantwinmale.m2 (the Kul
-- Tiran male with the Thin Twins' hair, beards and hat cuts, built by mod-subclass/tools/mkkultirantwin.py). Copies of
-- the Kul Tiran male's display 977368 and model 901229 from CoA Custom 2.0.6's tables.
DELETE FROM `creaturemodeldata_dbc` WHERE `ID` = 901399;
INSERT INTO `creaturemodeldata_dbc` (`ID`, `Flags`, `ModelName`, `SizeClass`, `ModelScale`, `BloodID`,
    `FootprintTextureID`, `FootprintTextureLength`, `FootprintTextureWidth`, `FootprintParticleScale`,
    `FoleyMaterialID`, `FootstepShakeSize`, `DeathThudShakeSize`, `SoundID`, `CollisionWidth`, `CollisionHeight`,
    `MountHeight`, `GeoBoxMinX`, `GeoBoxMinY`, `GeoBoxMinZ`, `GeoBoxMaxX`, `GeoBoxMaxY`, `GeoBoxMaxZ`,
    `WorldEffectScale`, `AttachedEffectScale`, `MissileCollisionRadius`, `MissileCollisionPush`,
    `MissileCollisionRaise`) VALUES
(901399, 2052, 'custom\\thintwins\\native\\male\\kultirantwinmale.mdx', 1, 1, 1, 1, 12, 14, 1, 0, 0, 0, 6008,
    0.6111, 2.0313, -0.008, -0.7144, -0.8492, -0.0064, 0.6661, 0.8995, 2.6146, 1, 1, 0, 0, 0);

DELETE FROM `creaturedisplayinfo_dbc` WHERE `ID` = 977603;
INSERT INTO `creaturedisplayinfo_dbc` (`ID`, `ModelID`, `SoundID`, `ExtendedDisplayInfoID`, `CreatureModelScale`,
    `CreatureModelAlpha`, `TextureVariation_1`, `TextureVariation_2`, `TextureVariation_3`, `PortraitTextureName`,
    `BloodLevel`, `BloodID`, `NPCSoundID`, `ParticleColorID`, `CreatureGeosetData`, `ObjectEffectPackageID`) VALUES
(977603, 901399, 6450, 0, 1, 255, '', '', '', '', 0, 0, 0, 0, 0, 0);
