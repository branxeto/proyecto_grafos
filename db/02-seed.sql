\c parque_atracciones
--
-- PostgreSQL database dump
--

\restrict JfQ44f5hybNcvt8rVQ4qitZnKyvd2ovO6d3kZSFg43KmSiNCBjfnzgitr2zuH0A

-- Dumped from database version 16.13 (Debian 16.13-1.pgdg13+1)
-- Dumped by pg_dump version 16.13 (Debian 16.13-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: atracciones; Type: TABLE DATA; Schema: public; Owner: usuario
--

INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('252b9b03-f770-4979-b3b2-f4ffecc3894d', 'Alice''s Curious Labyrinth', 2.774518, 48.874461, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('6bb88973-80d0-45cf-bffe-433f1c551362', 'Horse-Drawn Streetcars', 2.778806, 48.871058, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('63dfcdab-86c2-4185-99b1-5a353d81bb52', 'Adventure Isle', 2.77316, 48.872736, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('8ed1472a-4d2e-47f1-b848-353de0bc3670', 'Blanche-Neige et les Sept Nains®', 2.775298, 48.873445, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('03992704-698d-474b-a721-a5ac3498edb9', 'Buzz Lightyear Laser Blast', 2.777947, 48.87343, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 'Casey Jr. – le Petit Train du Cirque', 2.774151, 48.875176, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 'Indiana Jones™ and the Temple of Peril', 2.772029, 48.872429, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('7e426533-7727-47e5-8c8e-0dcd46198e57', 'La Cabane des Robinson', 2.773744, 48.872336, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('53895b6d-d25d-4e08-a489-0c3d47dd183f', 'Disneyland Railroad Frontierland Depot', 2.772255, 48.870246, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('a5afa85c-ee58-4f47-8626-fa4057e7d266', 'Disneyland Railroad Main Street Station', 2.77909, 48.870814, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 'Dumbo the Flying Elephant', 2.774606, 48.874152, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 'Frontierland Playground', 2.774223, 48.870336, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('38bafc85-cb48-488e-aa68-3e2d01ae6a10', 'La Galerie de la Belle au Bois Dormant', 2.776212, 48.873101, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('d8d9f62a-9fa3-4aae-a568-4225afc35924', 'Les Mystères du Nautilus', 2.779553, 48.873432, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 'La Tanière du Dragon', 2.775918, 48.87308, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('ced30c44-9b79-45de-a8c9-6347298756c1', 'Le Carrousel de Lancelot', 2.775168, 48.873908, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('594dabd8-ddc1-4835-aafa-f654e10ed2db', 'Les Voyages de Pinocchio', 2.775157, 48.873545, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('f0525c25-4ea2-49b7-aab5-150b27658fb6', 'Orbitron®', 2.778457, 48.873486, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 'Peter Pan''s Flight', 2.77408, 48.873838, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('14f756d6-d6fa-4200-8b41-db84ba294fa6', 'Phantom Manor', 2.776827, 48.870977, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 'Mad Hatter''s Tea Cups', 2.775025, 48.874365, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('d6c61231-8f9b-40fa-943a-fe1454e185e7', 'Main Street Vehicles', 2.778946, 48.871327, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('76e9e917-fe07-49d5-b604-f65d831210fa', 'Pirate Galleon', 2.773621, 48.872927, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 'Pirates of the Caribbean', 2.773381, 48.873493, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 'Star Wars Hyperspace Mountain', 2.778863, 48.873651, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('2aa73e46-8dcf-4201-b334-db31e6e6ca06', 'Pirates'' Beach', 2.773771, 48.87274, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('bcbd2214-0f75-4cae-8cff-087adf621330', 'Rustler Roundup Shootin'' Gallery', 2.775611, 48.871546, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('323bec06-fef7-4a60-989d-e3fcf9d3db7e', 'Thunder Mesa Riverboat Landing', 2.776563, 48.871173, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('07782089-5e83-4bee-8a39-735818551844', 'Le Passage Enchanté d''Aladdin', 2.775416, 48.872441, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('0d9296c0-a76c-4578-b0f9-2ff4b4e385b5', 'Disneyland Railroad Main Street Station', 2.779071, 48.870821, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 'Autopia, presented by Avis', 2.778797, 48.873417, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('9056906c-0030-4951-be5e-44ac1f273491', 'Le Pays des Contes de Fées, presented by Vittel', 2.774483, 48.87519, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('351af0dc-cd77-45f5-b6c2-a59e871b5a43', 'Disneyland Railroad Discoveryland Station', 2.778446, 48.874733, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('0216ad22-bada-4303-9635-d7350a942fbc', 'Disneyland Railroad Fantasyland Station', 2.773755, 48.874647, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('852d957c-382e-4afb-bb74-70c9a79055df', 'Big Thunder Mountain', 2.774787, 48.871528, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('ce87a0fe-c644-475e-abb6-9727e05cebff', '"it''s a small world"', 2.776084, 48.87469, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('5d10b8b2-7d34-4794-8857-76688e5864bc', 'Star Tours: The Adventures Continue*', 2.778782, 48.874677, 'ATTRACTION');
INSERT INTO public.atracciones (id, nombre, longitud, latitud, entitytype) VALUES ('a970c245-4924-48bd-bced-efc14850b116', 'Mickey’s PhilharMagic', 2.7798494696617126, 48.87445952598315, 'ATTRACTION');


--
-- Data for Name: conexiones_parques; Type: TABLE DATA; Schema: public; Owner: usuario
--

INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (1, '63dfcdab-86c2-4185-99b1-5a353d81bb52', '7e426533-7727-47e5-8c8e-0dcd46198e57', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (2, '7e426533-7727-47e5-8c8e-0dcd46198e57', '63dfcdab-86c2-4185-99b1-5a353d81bb52', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (3, '63dfcdab-86c2-4185-99b1-5a353d81bb52', '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (4, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', '63dfcdab-86c2-4185-99b1-5a353d81bb52', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (5, '252b9b03-f770-4979-b3b2-f4ffecc3894d', '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (6, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', '252b9b03-f770-4979-b3b2-f4ffecc3894d', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (7, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (8, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', '252b9b03-f770-4979-b3b2-f4ffecc3894d', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (9, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', '351af0dc-cd77-45f5-b6c2-a59e871b5a43', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (10, '351af0dc-cd77-45f5-b6c2-a59e871b5a43', '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (11, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', '5d10b8b2-7d34-4794-8857-76688e5864bc', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (12, '5d10b8b2-7d34-4794-8857-76688e5864bc', '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (13, '852d957c-382e-4afb-bb74-70c9a79055df', '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (14, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', '852d957c-382e-4afb-bb74-70c9a79055df', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (15, '852d957c-382e-4afb-bb74-70c9a79055df', '14f756d6-d6fa-4200-8b41-db84ba294fa6', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (16, '14f756d6-d6fa-4200-8b41-db84ba294fa6', '852d957c-382e-4afb-bb74-70c9a79055df', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (17, '852d957c-382e-4afb-bb74-70c9a79055df', '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (18, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', '852d957c-382e-4afb-bb74-70c9a79055df', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (19, '8ed1472a-4d2e-47f1-b848-353de0bc3670', 'ced30c44-9b79-45de-a8c9-6347298756c1', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (20, 'ced30c44-9b79-45de-a8c9-6347298756c1', '8ed1472a-4d2e-47f1-b848-353de0bc3670', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (21, '8ed1472a-4d2e-47f1-b848-353de0bc3670', '594dabd8-ddc1-4835-aafa-f654e10ed2db', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (22, '594dabd8-ddc1-4835-aafa-f654e10ed2db', '8ed1472a-4d2e-47f1-b848-353de0bc3670', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (23, '03992704-698d-474b-a721-a5ac3498edb9', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (24, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', '03992704-698d-474b-a721-a5ac3498edb9', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (25, '03992704-698d-474b-a721-a5ac3498edb9', 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (26, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', '03992704-698d-474b-a721-a5ac3498edb9', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (27, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 'ce87a0fe-c644-475e-abb6-9727e05cebff', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (28, 'ce87a0fe-c644-475e-abb6-9727e05cebff', '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (29, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', '9056906c-0030-4951-be5e-44ac1f273491', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (30, '9056906c-0030-4951-be5e-44ac1f273491', '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (31, '351af0dc-cd77-45f5-b6c2-a59e871b5a43', '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (32, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', '351af0dc-cd77-45f5-b6c2-a59e871b5a43', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (33, '0216ad22-bada-4303-9635-d7350a942fbc', '9056906c-0030-4951-be5e-44ac1f273491', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (34, '9056906c-0030-4951-be5e-44ac1f273491', '0216ad22-bada-4303-9635-d7350a942fbc', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (35, '53895b6d-d25d-4e08-a489-0c3d47dd183f', '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (36, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', '53895b6d-d25d-4e08-a489-0c3d47dd183f', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (37, '0d9296c0-a76c-4578-b0f9-2ff4b4e385b5', '6bb88973-80d0-45cf-bffe-433f1c551362', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (38, '6bb88973-80d0-45cf-bffe-433f1c551362', '0d9296c0-a76c-4578-b0f9-2ff4b4e385b5', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (39, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', '252b9b03-f770-4979-b3b2-f4ffecc3894d', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (40, '252b9b03-f770-4979-b3b2-f4ffecc3894d', '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (41, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 'a970c245-4924-48bd-bced-efc14850b116', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (42, 'a970c245-4924-48bd-bced-efc14850b116', '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (43, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', '53895b6d-d25d-4e08-a489-0c3d47dd183f', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (44, '53895b6d-d25d-4e08-a489-0c3d47dd183f', '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (45, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 'bcbd2214-0f75-4cae-8cff-087adf621330', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (46, 'bcbd2214-0f75-4cae-8cff-087adf621330', '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (47, '6bb88973-80d0-45cf-bffe-433f1c551362', '0d9296c0-a76c-4578-b0f9-2ff4b4e385b5', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (48, '0d9296c0-a76c-4578-b0f9-2ff4b4e385b5', '6bb88973-80d0-45cf-bffe-433f1c551362', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (49, '6bb88973-80d0-45cf-bffe-433f1c551362', 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (50, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', '6bb88973-80d0-45cf-bffe-433f1c551362', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (51, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', '852d957c-382e-4afb-bb74-70c9a79055df', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (52, '852d957c-382e-4afb-bb74-70c9a79055df', '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (53, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (54, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (55, 'ce87a0fe-c644-475e-abb6-9727e05cebff', '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (56, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 'ce87a0fe-c644-475e-abb6-9727e05cebff', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (57, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (58, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 'ce87a0fe-c644-475e-abb6-9727e05cebff', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (59, 'ce87a0fe-c644-475e-abb6-9727e05cebff', '5d10b8b2-7d34-4794-8857-76688e5864bc', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (60, '5d10b8b2-7d34-4794-8857-76688e5864bc', 'ce87a0fe-c644-475e-abb6-9727e05cebff', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (61, '7e426533-7727-47e5-8c8e-0dcd46198e57', '63dfcdab-86c2-4185-99b1-5a353d81bb52', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (62, '63dfcdab-86c2-4185-99b1-5a353d81bb52', '7e426533-7727-47e5-8c8e-0dcd46198e57', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (63, '7e426533-7727-47e5-8c8e-0dcd46198e57', '07782089-5e83-4bee-8a39-735818551844', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (64, '07782089-5e83-4bee-8a39-735818551844', '7e426533-7727-47e5-8c8e-0dcd46198e57', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (65, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', '03992704-698d-474b-a721-a5ac3498edb9', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (66, '03992704-698d-474b-a721-a5ac3498edb9', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (67, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (68, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (69, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 'ced30c44-9b79-45de-a8c9-6347298756c1', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (70, 'ced30c44-9b79-45de-a8c9-6347298756c1', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (71, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 4);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (72, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 4);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (73, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', '14f756d6-d6fa-4200-8b41-db84ba294fa6', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (74, '14f756d6-d6fa-4200-8b41-db84ba294fa6', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (75, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (76, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (77, 'ced30c44-9b79-45de-a8c9-6347298756c1', '8ed1472a-4d2e-47f1-b848-353de0bc3670', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (78, '8ed1472a-4d2e-47f1-b848-353de0bc3670', 'ced30c44-9b79-45de-a8c9-6347298756c1', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (79, 'ced30c44-9b79-45de-a8c9-6347298756c1', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (80, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 'ced30c44-9b79-45de-a8c9-6347298756c1', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (81, '07782089-5e83-4bee-8a39-735818551844', '7e426533-7727-47e5-8c8e-0dcd46198e57', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (82, '7e426533-7727-47e5-8c8e-0dcd46198e57', '07782089-5e83-4bee-8a39-735818551844', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (83, '9056906c-0030-4951-be5e-44ac1f273491', '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (84, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', '9056906c-0030-4951-be5e-44ac1f273491', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (85, '9056906c-0030-4951-be5e-44ac1f273491', '0216ad22-bada-4303-9635-d7350a942fbc', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (86, '0216ad22-bada-4303-9635-d7350a942fbc', '9056906c-0030-4951-be5e-44ac1f273491', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (87, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', '5d10b8b2-7d34-4794-8857-76688e5864bc', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (88, '5d10b8b2-7d34-4794-8857-76688e5864bc', 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (89, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (90, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (91, '594dabd8-ddc1-4835-aafa-f654e10ed2db', '8ed1472a-4d2e-47f1-b848-353de0bc3670', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (92, '8ed1472a-4d2e-47f1-b848-353de0bc3670', '594dabd8-ddc1-4835-aafa-f654e10ed2db', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (93, '594dabd8-ddc1-4835-aafa-f654e10ed2db', '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (94, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', '594dabd8-ddc1-4835-aafa-f654e10ed2db', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (95, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', '252b9b03-f770-4979-b3b2-f4ffecc3894d', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (96, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (97, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 'ce87a0fe-c644-475e-abb6-9727e05cebff', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (98, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (99, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', '6bb88973-80d0-45cf-bffe-433f1c551362', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (100, '6bb88973-80d0-45cf-bffe-433f1c551362', 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (101, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 4);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (102, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 4);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (103, 'a970c245-4924-48bd-bced-efc14850b116', '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (104, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 'a970c245-4924-48bd-bced-efc14850b116', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (105, 'a970c245-4924-48bd-bced-efc14850b116', '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (106, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 'a970c245-4924-48bd-bced-efc14850b116', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (107, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', '03992704-698d-474b-a721-a5ac3498edb9', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (108, '03992704-698d-474b-a721-a5ac3498edb9', 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (109, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (110, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (111, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', '594dabd8-ddc1-4835-aafa-f654e10ed2db', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (112, '594dabd8-ddc1-4835-aafa-f654e10ed2db', '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (113, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 'a970c245-4924-48bd-bced-efc14850b116', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (114, 'a970c245-4924-48bd-bced-efc14850b116', '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 5);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (115, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (116, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (117, '14f756d6-d6fa-4200-8b41-db84ba294fa6', '852d957c-382e-4afb-bb74-70c9a79055df', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (118, '852d957c-382e-4afb-bb74-70c9a79055df', '14f756d6-d6fa-4200-8b41-db84ba294fa6', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (119, '14f756d6-d6fa-4200-8b41-db84ba294fa6', '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (120, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', '14f756d6-d6fa-4200-8b41-db84ba294fa6', 3);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (121, '76e9e917-fe07-49d5-b604-f65d831210fa', '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (122, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', '76e9e917-fe07-49d5-b604-f65d831210fa', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (123, '76e9e917-fe07-49d5-b604-f65d831210fa', '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (124, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', '76e9e917-fe07-49d5-b604-f65d831210fa', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (125, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', '63dfcdab-86c2-4185-99b1-5a353d81bb52', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (126, '63dfcdab-86c2-4185-99b1-5a353d81bb52', '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (127, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', '76e9e917-fe07-49d5-b604-f65d831210fa', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (128, '76e9e917-fe07-49d5-b604-f65d831210fa', '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (129, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (130, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (131, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (132, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (133, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', '76e9e917-fe07-49d5-b604-f65d831210fa', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (134, '76e9e917-fe07-49d5-b604-f65d831210fa', '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (135, 'bcbd2214-0f75-4cae-8cff-087adf621330', '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (136, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 'bcbd2214-0f75-4cae-8cff-087adf621330', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (137, 'bcbd2214-0f75-4cae-8cff-087adf621330', '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (138, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 'bcbd2214-0f75-4cae-8cff-087adf621330', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (139, '5d10b8b2-7d34-4794-8857-76688e5864bc', '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (140, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', '5d10b8b2-7d34-4794-8857-76688e5864bc', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (141, '5d10b8b2-7d34-4794-8857-76688e5864bc', 'ce87a0fe-c644-475e-abb6-9727e05cebff', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (142, 'ce87a0fe-c644-475e-abb6-9727e05cebff', '5d10b8b2-7d34-4794-8857-76688e5864bc', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (143, '5d10b8b2-7d34-4794-8857-76688e5864bc', 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (144, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', '5d10b8b2-7d34-4794-8857-76688e5864bc', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (145, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (146, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (147, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (148, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (149, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', '852d957c-382e-4afb-bb74-70c9a79055df', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (150, '852d957c-382e-4afb-bb74-70c9a79055df', '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 2);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (151, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 'bcbd2214-0f75-4cae-8cff-087adf621330', 1);
INSERT INTO public.conexiones_parques (id, atraccion_1_id, atraccion_2_id, tiempo_recorrer) VALUES (152, 'bcbd2214-0f75-4cae-8cff-087adf621330', '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 1);


--
-- Data for Name: tiempos_espera; Type: TABLE DATA; Schema: public; Owner: usuario
--

INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (1, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 10, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (2, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 9, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (3, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 11, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (4, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 7, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (5, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 9, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (6, 'ce87a0fe-c644-475e-abb6-9727e05cebff', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (7, '63dfcdab-86c2-4185-99b1-5a353d81bb52', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (8, '63dfcdab-86c2-4185-99b1-5a353d81bb52', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (9, '63dfcdab-86c2-4185-99b1-5a353d81bb52', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (10, '63dfcdab-86c2-4185-99b1-5a353d81bb52', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (11, '63dfcdab-86c2-4185-99b1-5a353d81bb52', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (12, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 5, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (13, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 5, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (14, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 5, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (15, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 5, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (16, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 5, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (17, '252b9b03-f770-4979-b3b2-f4ffecc3894d', 5, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (18, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 30, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (19, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 41, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (20, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 29, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (21, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 31, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (22, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 30, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (23, '3a1cd3f7-9c42-4f9b-90fa-dab7ba113862', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (24, '852d957c-382e-4afb-bb74-70c9a79055df', 49, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (25, '852d957c-382e-4afb-bb74-70c9a79055df', 59, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (26, '852d957c-382e-4afb-bb74-70c9a79055df', 57, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (27, '852d957c-382e-4afb-bb74-70c9a79055df', 40, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (28, '852d957c-382e-4afb-bb74-70c9a79055df', 52, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (29, '852d957c-382e-4afb-bb74-70c9a79055df', 7, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (30, '8ed1472a-4d2e-47f1-b848-353de0bc3670', 19, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (31, '8ed1472a-4d2e-47f1-b848-353de0bc3670', 24, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (32, '8ed1472a-4d2e-47f1-b848-353de0bc3670', 27, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (33, '8ed1472a-4d2e-47f1-b848-353de0bc3670', 27, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (34, '8ed1472a-4d2e-47f1-b848-353de0bc3670', 26, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (35, '03992704-698d-474b-a721-a5ac3498edb9', 38, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (36, '03992704-698d-474b-a721-a5ac3498edb9', 31, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (37, '03992704-698d-474b-a721-a5ac3498edb9', 37, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (38, '03992704-698d-474b-a721-a5ac3498edb9', 33, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (39, '03992704-698d-474b-a721-a5ac3498edb9', 38, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (40, '03992704-698d-474b-a721-a5ac3498edb9', 4, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (41, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 12, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (42, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 23, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (43, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 15, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (44, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 13, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (45, '7ff5d512-aed5-479a-8b3d-9bd1efb4177b', 13, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (46, '351af0dc-cd77-45f5-b6c2-a59e871b5a43', 35, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (47, '351af0dc-cd77-45f5-b6c2-a59e871b5a43', 32, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (48, '351af0dc-cd77-45f5-b6c2-a59e871b5a43', 40, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (49, '351af0dc-cd77-45f5-b6c2-a59e871b5a43', 40, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (50, '0216ad22-bada-4303-9635-d7350a942fbc', 34, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (51, '0216ad22-bada-4303-9635-d7350a942fbc', 26, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (52, '0216ad22-bada-4303-9635-d7350a942fbc', 31, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (53, '0216ad22-bada-4303-9635-d7350a942fbc', 33, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (54, '0216ad22-bada-4303-9635-d7350a942fbc', 36, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (55, 'a5afa85c-ee58-4f47-8626-fa4057e7d266', 30, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (56, 'a5afa85c-ee58-4f47-8626-fa4057e7d266', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (57, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 23, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (58, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 25, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (59, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 22, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (60, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 24, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (61, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 26, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (62, '46406e4a-4a02-4d30-89bc-ef1ed63c1ff9', 5, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (63, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (64, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (65, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (66, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (67, '03871aa6-a0b5-41ee-8fd3-b2f4b8dccc79', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (68, '6bb88973-80d0-45cf-bffe-433f1c551362', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (69, '6bb88973-80d0-45cf-bffe-433f1c551362', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (70, '6bb88973-80d0-45cf-bffe-433f1c551362', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (71, '6bb88973-80d0-45cf-bffe-433f1c551362', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (72, '6bb88973-80d0-45cf-bffe-433f1c551362', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (73, '6bb88973-80d0-45cf-bffe-433f1c551362', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (74, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 21, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (75, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 20, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (76, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 24, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (77, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 15, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (78, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 26, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (79, '5d0ce227-7ad0-4402-a95b-6cf56f25a8ec', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (80, '7e426533-7727-47e5-8c8e-0dcd46198e57', 5, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (81, '7e426533-7727-47e5-8c8e-0dcd46198e57', 5, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (82, '7e426533-7727-47e5-8c8e-0dcd46198e57', 5, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (83, '7e426533-7727-47e5-8c8e-0dcd46198e57', 5, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (84, '7e426533-7727-47e5-8c8e-0dcd46198e57', 5, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (85, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (86, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (87, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (88, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (89, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (90, '38bafc85-cb48-488e-aa68-3e2d01ae6a10', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (91, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (92, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (93, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (94, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (95, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (96, '83fa9e7f-4a25-4bee-8e61-4fb8c59cd350', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (97, 'ced30c44-9b79-45de-a8c9-6347298756c1', 11, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (98, 'ced30c44-9b79-45de-a8c9-6347298756c1', 9, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (99, 'ced30c44-9b79-45de-a8c9-6347298756c1', 10, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (100, 'ced30c44-9b79-45de-a8c9-6347298756c1', 7, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (101, 'ced30c44-9b79-45de-a8c9-6347298756c1', 13, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (102, '07782089-5e83-4bee-8a39-735818551844', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (103, '07782089-5e83-4bee-8a39-735818551844', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (104, '07782089-5e83-4bee-8a39-735818551844', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (105, '07782089-5e83-4bee-8a39-735818551844', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (106, '07782089-5e83-4bee-8a39-735818551844', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (107, '9056906c-0030-4951-be5e-44ac1f273491', 6, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (108, '9056906c-0030-4951-be5e-44ac1f273491', 5, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (109, '9056906c-0030-4951-be5e-44ac1f273491', 6, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (110, '9056906c-0030-4951-be5e-44ac1f273491', 5, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (111, '9056906c-0030-4951-be5e-44ac1f273491', 7, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (112, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 5, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (113, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 5, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (114, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 5, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (115, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 5, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (116, 'd8d9f62a-9fa3-4aae-a568-4225afc35924', 5, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (117, '594dabd8-ddc1-4835-aafa-f654e10ed2db', 24, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (118, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 5, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (119, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 6, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (120, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 6, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (121, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 6, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (122, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 6, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (123, 'bcc5567f-f00b-4a7d-8ee6-526cc8d3d5de', 5, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (124, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 5, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (125, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 5, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (126, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 5, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (127, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 5, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (128, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 5, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (129, 'd6c61231-8f9b-40fa-943a-fe1454e185e7', 4, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (130, 'a970c245-4924-48bd-bced-efc14850b116', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (131, 'a970c245-4924-48bd-bced-efc14850b116', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (132, 'a970c245-4924-48bd-bced-efc14850b116', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (133, 'a970c245-4924-48bd-bced-efc14850b116', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (134, 'a970c245-4924-48bd-bced-efc14850b116', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (135, 'a970c245-4924-48bd-bced-efc14850b116', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (136, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 30, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (137, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 28, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (138, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 30, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (139, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 29, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (140, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 33, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (141, 'f0525c25-4ea2-49b7-aab5-150b27658fb6', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (142, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 51, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (143, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 52, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (144, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 57, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (145, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 56, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (146, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 56, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (147, '7c5b2c2d-1082-4e5c-b155-dc492db16e6e', 19, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (148, '14f756d6-d6fa-4200-8b41-db84ba294fa6', 21, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (149, '14f756d6-d6fa-4200-8b41-db84ba294fa6', 14, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (150, '14f756d6-d6fa-4200-8b41-db84ba294fa6', 14, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (151, '14f756d6-d6fa-4200-8b41-db84ba294fa6', 12, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (152, '14f756d6-d6fa-4200-8b41-db84ba294fa6', 16, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (153, '14f756d6-d6fa-4200-8b41-db84ba294fa6', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (154, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 17, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (155, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 18, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (156, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 19, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (157, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 14, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (158, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 18, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (159, '0d822af0-bf02-47a7-bc29-672d2fa4f7ab', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (160, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (161, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (162, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (163, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (164, '2aa73e46-8dcf-4201-b334-db31e6e6ca06', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (165, 'bcbd2214-0f75-4cae-8cff-087adf621330', 0, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (166, 'bcbd2214-0f75-4cae-8cff-087adf621330', 0, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (167, 'bcbd2214-0f75-4cae-8cff-087adf621330', 0, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (168, 'bcbd2214-0f75-4cae-8cff-087adf621330', 0, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (169, 'bcbd2214-0f75-4cae-8cff-087adf621330', 0, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (170, 'bcbd2214-0f75-4cae-8cff-087adf621330', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (171, '5d10b8b2-7d34-4794-8857-76688e5864bc', 9, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (172, '5d10b8b2-7d34-4794-8857-76688e5864bc', 11, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (173, '5d10b8b2-7d34-4794-8857-76688e5864bc', 7, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (174, '5d10b8b2-7d34-4794-8857-76688e5864bc', 10, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (175, '5d10b8b2-7d34-4794-8857-76688e5864bc', 10, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (176, '5d10b8b2-7d34-4794-8857-76688e5864bc', 0, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (177, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 22, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (178, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 24, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (179, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 25, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (180, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 23, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (181, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 27, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (182, 'ddca340c-7ba1-4f23-89eb-0d3d52c84bda', 5, '2026-11-06');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (183, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 20, '2026-11-01');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (184, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 20, '2026-11-02');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (185, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 20, '2026-11-03');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (186, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 20, '2026-11-04');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (187, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 20, '2026-11-05');
INSERT INTO public.tiempos_espera (id, atraccion_id, tiempo_espera_minutos, dia) VALUES (188, '323bec06-fef7-4a60-989d-e3fcf9d3db7e', 20, '2026-11-06');


--
-- Name: conexiones_parques_id_seq; Type: SEQUENCE SET; Schema: public; Owner: usuario
--

SELECT pg_catalog.setval('public.conexiones_parques_id_seq', 152, true);


--
-- Name: tiempos_espera_id_seq; Type: SEQUENCE SET; Schema: public; Owner: usuario
--

SELECT pg_catalog.setval('public.tiempos_espera_id_seq', 188, true);


--
-- PostgreSQL database dump complete
--

\unrestrict JfQ44f5hybNcvt8rVQ4qitZnKyvd2ovO6d3kZSFg43KmSiNCBjfnzgitr2zuH0A

