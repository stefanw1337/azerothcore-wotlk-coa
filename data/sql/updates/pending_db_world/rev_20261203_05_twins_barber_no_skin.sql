-- The Twins' barber offers no skin colours: removes the skin styles an earlier rev_20261203_04 added.
DELETE FROM `barbershopstyle_dbc` WHERE `ID` IN (9640, 9641, 9642, 9643, 9690, 9691, 9692, 9693);
