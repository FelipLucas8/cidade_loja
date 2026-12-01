BEGIN TRANSACTION;
CREATE TABLE movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    variant_id INTEGER NOT NULL REFERENCES variants(id) ON DELETE CASCADE,
    delta INTEGER NOT NULL,
    reason TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
, unit_price_cents INTEGER, unit_cost_cents INTEGER, channel TEXT NOT NULL DEFAULT '', ref_id INTEGER, order_id INTEGER);
INSERT INTO "movements" VALUES(1,1,9,'entrada','Estoque inicial (exemplo)','2026-10-18T18:43:48+00:00',NULL,3200,'',NULL,NULL);
INSERT INTO "movements" VALUES(2,1,-1,'venda','','2026-11-23T10:37:48+00:00',7990,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(3,1,-1,'venda','','2026-10-22T18:38:48+00:00',7490,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(4,1,-1,'venda','','2026-10-24T10:16:48+00:00',7990,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(5,2,12,'entrada','Estoque inicial (exemplo)','2026-10-18T18:43:48+00:00',NULL,3200,'',NULL,NULL);
INSERT INTO "movements" VALUES(6,2,-1,'venda','','2026-11-07T18:07:48+00:00',6990,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(7,2,-1,'venda','','2026-10-22T18:08:48+00:00',7990,3200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(8,3,13,'entrada','Estoque inicial (exemplo)','2026-10-18T18:43:48+00:00',NULL,3200,'',NULL,NULL);
INSERT INTO "movements" VALUES(9,3,-1,'venda','','2026-11-07T14:08:48+00:00',7990,3200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(10,3,-1,'venda','','2026-11-05T15:20:48+00:00',7990,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(11,3,-1,'venda','','2026-11-07T18:04:48+00:00',7990,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(12,3,-1,'venda','','2026-11-12T13:14:48+00:00',6990,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(13,3,-1,'venda','','2026-10-22T15:59:48+00:00',7990,3200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(14,4,9,'entrada','Estoque inicial (exemplo)','2026-10-18T18:43:48+00:00',NULL,3200,'',NULL,NULL);
INSERT INTO "movements" VALUES(15,4,-1,'venda','','2026-10-28T12:57:48+00:00',7490,3200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(16,4,-1,'venda','','2026-11-23T17:11:48+00:00',7490,3200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(17,4,-1,'venda','','2026-11-21T11:17:48+00:00',7990,3200,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(18,4,-1,'venda','','2026-10-20T12:59:48+00:00',7990,3200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(19,4,-1,'venda','','2026-10-31T11:39:48+00:00',7990,3200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(20,4,-1,'venda','','2026-11-04T17:40:48+00:00',7990,3200,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(21,5,7,'entrada','Estoque inicial (exemplo)','2026-10-10T18:43:48+00:00',NULL,4100,'',NULL,NULL);
INSERT INTO "movements" VALUES(22,5,-1,'venda','','2026-10-14T18:14:48+00:00',9990,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(23,5,-1,'venda','','2026-11-10T18:30:48+00:00',9990,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(24,5,-1,'venda','','2026-11-13T11:45:48+00:00',9490,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(25,5,-1,'venda','','2026-10-13T10:26:48+00:00',9990,4100,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(26,6,14,'entrada','Estoque inicial (exemplo)','2026-10-10T18:43:48+00:00',NULL,4100,'',NULL,NULL);
INSERT INTO "movements" VALUES(27,6,-1,'venda','','2026-10-12T13:00:48+00:00',9490,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(28,6,-1,'venda','','2026-10-20T16:29:48+00:00',9990,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(29,6,-1,'venda','','2026-11-07T16:27:48+00:00',9990,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(30,6,-1,'venda','','2026-10-14T09:07:48+00:00',9990,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(31,6,-1,'venda','','2026-11-09T09:02:48+00:00',9990,4100,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(32,6,-1,'venda','','2026-11-01T07:52:48+00:00',8990,4100,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(33,6,-1,'venda','','2026-10-13T17:13:48+00:00',9490,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(34,6,-1,'venda','','2026-10-19T11:33:48+00:00',9990,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(35,7,11,'entrada','Estoque inicial (exemplo)','2026-10-10T18:43:48+00:00',NULL,4100,'',NULL,NULL);
INSERT INTO "movements" VALUES(36,7,-1,'venda','','2026-10-21T10:37:48+00:00',9990,4100,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(37,7,-1,'venda','','2026-10-19T09:19:48+00:00',9990,4100,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(38,7,-1,'venda','','2026-10-14T09:20:48+00:00',9490,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(39,7,-1,'venda','','2026-10-10T11:13:48+00:00',9490,4100,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(40,7,-1,'venda','','2026-10-22T12:56:48+00:00',9990,4100,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(41,7,-1,'venda','','2026-10-20T10:42:48+00:00',9990,4100,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(42,8,7,'entrada','Estoque inicial (exemplo)','2026-10-15T18:43:48+00:00',NULL,8200,'',NULL,NULL);
INSERT INTO "movements" VALUES(43,8,-1,'venda','','2026-11-25T10:24:48+00:00',18990,8200,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(44,8,-1,'venda','','2026-11-09T12:45:48+00:00',18990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(45,8,-1,'venda','','2026-11-08T09:54:48+00:00',17990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(46,9,12,'entrada','Estoque inicial (exemplo)','2026-10-15T18:43:48+00:00',NULL,8200,'',NULL,NULL);
INSERT INTO "movements" VALUES(47,9,-1,'venda','','2026-10-31T14:52:48+00:00',18990,8200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(48,9,-1,'venda','','2026-11-18T15:10:48+00:00',18490,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(49,9,-1,'venda','','2026-11-25T14:13:48+00:00',18990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(50,9,-1,'venda','','2026-11-14T10:52:48+00:00',18990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(51,9,-1,'venda','','2026-10-24T15:13:48+00:00',18990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(52,9,-1,'venda','','2026-10-16T08:50:48+00:00',18990,8200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(53,9,-1,'venda','','2026-11-14T08:38:48+00:00',18990,8200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(54,10,11,'entrada','Estoque inicial (exemplo)','2026-10-15T18:43:48+00:00',NULL,8200,'',NULL,NULL);
INSERT INTO "movements" VALUES(55,10,-1,'venda','','2026-11-10T16:16:48+00:00',18990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(56,10,-1,'venda','','2026-11-02T12:14:48+00:00',18490,8200,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(57,10,-1,'venda','','2026-11-02T16:33:48+00:00',18990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(58,10,-1,'venda','','2026-10-18T08:34:48+00:00',17990,8200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(59,10,-1,'venda','','2026-11-04T13:34:48+00:00',17990,8200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(60,10,-1,'venda','','2026-10-25T08:37:48+00:00',17990,8200,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(61,10,-1,'venda','','2026-11-12T14:51:48+00:00',18990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(62,10,-1,'venda','','2026-10-21T10:28:48+00:00',17990,8200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(63,11,9,'entrada','Estoque inicial (exemplo)','2026-10-22T18:43:48+00:00',NULL,7000,'',NULL,NULL);
INSERT INTO "movements" VALUES(64,11,-1,'venda','','2026-11-24T12:46:48+00:00',15490,7000,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(65,11,-1,'venda','','2026-10-28T10:17:48+00:00',14990,7000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(66,11,-1,'venda','','2026-11-09T10:42:48+00:00',15490,7000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(67,11,-1,'venda','','2026-11-01T16:32:48+00:00',15990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(68,11,-1,'venda','','2026-11-22T10:40:48+00:00',15990,7000,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(69,11,-1,'venda','','2026-11-08T10:53:48+00:00',15990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(70,12,7,'entrada','Estoque inicial (exemplo)','2026-10-22T18:43:48+00:00',NULL,7000,'',NULL,NULL);
INSERT INTO "movements" VALUES(71,12,-1,'venda','','2026-10-25T17:11:48+00:00',15490,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(72,12,-1,'venda','','2026-10-25T11:23:48+00:00',14990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(73,13,10,'entrada','Estoque inicial (exemplo)','2026-10-22T18:43:48+00:00',NULL,7000,'',NULL,NULL);
INSERT INTO "movements" VALUES(74,13,-1,'venda','','2026-10-23T11:11:48+00:00',14990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(75,13,-1,'venda','','2026-11-18T09:47:48+00:00',15990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(76,13,-1,'venda','','2026-11-19T11:35:48+00:00',15490,7000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(77,13,-1,'venda','','2026-10-23T17:01:48+00:00',15990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(78,13,-1,'venda','','2026-10-23T16:46:48+00:00',15990,7000,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(79,13,-1,'venda','','2026-11-14T16:27:48+00:00',15990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(80,14,5,'entrada','Estoque inicial (exemplo)','2026-10-22T18:43:48+00:00',NULL,7000,'',NULL,NULL);
INSERT INTO "movements" VALUES(81,14,-1,'venda','','2026-11-13T11:33:48+00:00',15990,7000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(82,14,-1,'venda','','2026-11-09T12:22:48+00:00',15490,7000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(83,14,-1,'venda','','2026-10-25T13:42:48+00:00',15990,7000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(84,15,7,'entrada','Estoque inicial (exemplo)','2026-10-06T18:43:48+00:00',NULL,10500,'',NULL,NULL);
INSERT INTO "movements" VALUES(85,15,-1,'venda','','2026-10-13T13:10:48+00:00',21990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(86,15,-1,'venda','','2026-10-23T16:45:48+00:00',22990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(87,15,-1,'venda','','2026-10-17T17:46:48+00:00',22990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(88,15,-1,'venda','','2026-10-12T07:51:48+00:00',22990,10500,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(89,15,-1,'venda','','2026-10-09T09:12:48+00:00',22990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(90,16,7,'entrada','Estoque inicial (exemplo)','2026-10-06T18:43:48+00:00',NULL,10500,'',NULL,NULL);
INSERT INTO "movements" VALUES(91,16,-1,'venda','','2026-10-20T11:46:48+00:00',22990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(92,16,-1,'venda','','2026-10-23T14:38:48+00:00',21990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(93,16,-1,'venda','','2026-10-22T11:43:48+00:00',22990,10500,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(94,16,-1,'venda','','2026-10-17T09:35:48+00:00',22990,10500,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(95,17,9,'entrada','Estoque inicial (exemplo)','2026-10-06T18:43:48+00:00',NULL,10500,'',NULL,NULL);
INSERT INTO "movements" VALUES(96,17,-1,'venda','','2026-10-22T16:27:48+00:00',22990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(97,17,-1,'venda','','2026-10-16T08:24:48+00:00',21990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(98,17,-1,'venda','','2026-10-09T08:32:48+00:00',22990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(99,17,-1,'venda','','2026-10-17T18:43:48+00:00',22990,10500,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(100,17,-1,'venda','','2026-10-19T10:13:48+00:00',22990,10500,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(101,17,-1,'venda','','2026-10-12T08:12:48+00:00',21990,10500,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(102,17,-1,'venda','','2026-10-16T15:29:48+00:00',22990,10500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(103,18,7,'entrada','Estoque inicial (exemplo)','2026-10-30T18:43:48+00:00',NULL,11800,'',NULL,NULL);
INSERT INTO "movements" VALUES(104,18,-1,'venda','','2026-11-24T16:43:48+00:00',24990,11800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(105,18,-1,'venda','','2026-11-02T14:16:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(106,18,-1,'venda','','2026-11-23T07:50:48+00:00',24490,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(107,18,-1,'venda','','2026-11-04T14:05:48+00:00',24990,11800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(108,18,-1,'venda','','2026-11-16T18:14:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(109,19,8,'entrada','Estoque inicial (exemplo)','2026-10-30T18:43:48+00:00',NULL,11800,'',NULL,NULL);
INSERT INTO "movements" VALUES(110,19,-1,'venda','','2026-11-25T14:20:48+00:00',24990,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(111,19,-1,'venda','','2026-11-15T15:41:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(112,19,-1,'venda','','2026-11-14T16:43:48+00:00',24990,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(113,19,-1,'venda','','2026-11-23T11:26:48+00:00',23990,11800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(114,20,8,'entrada','Estoque inicial (exemplo)','2026-10-30T18:43:48+00:00',NULL,11800,'',NULL,NULL);
INSERT INTO "movements" VALUES(115,20,-1,'venda','','2026-11-09T18:38:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(116,20,-1,'venda','','2026-11-21T12:06:48+00:00',24990,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(117,20,-1,'venda','','2026-11-25T14:24:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(118,21,10,'entrada','Estoque inicial (exemplo)','2026-10-30T18:43:48+00:00',NULL,11800,'',NULL,NULL);
INSERT INTO "movements" VALUES(119,21,-1,'venda','','2026-11-01T16:01:48+00:00',23990,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(120,21,-1,'venda','','2026-11-01T12:57:48+00:00',24490,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(121,21,-1,'venda','','2026-11-16T09:02:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(122,21,-1,'venda','','2026-10-30T10:03:48+00:00',24490,11800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(123,21,-1,'venda','','2026-11-03T10:35:48+00:00',23990,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(124,21,-1,'venda','','2026-11-07T17:51:48+00:00',23990,11800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(125,22,10,'entrada','Estoque inicial (exemplo)','2026-10-30T18:43:48+00:00',NULL,11800,'',NULL,NULL);
INSERT INTO "movements" VALUES(126,22,-1,'venda','','2026-11-05T15:38:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(127,22,-1,'venda','','2026-11-21T08:20:48+00:00',24990,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(128,22,-1,'venda','','2026-10-30T11:08:48+00:00',24990,11800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(129,22,-1,'venda','','2026-11-25T08:09:48+00:00',24990,11800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(130,22,-1,'venda','','2026-11-17T18:14:48+00:00',24990,11800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(131,22,-1,'venda','','2026-11-09T10:38:48+00:00',23990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(132,22,-1,'venda','','2026-11-02T11:27:48+00:00',24990,11800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(133,23,10,'entrada','Estoque inicial (exemplo)','2026-10-23T18:43:48+00:00',NULL,4800,'',NULL,NULL);
INSERT INTO "movements" VALUES(134,23,-1,'venda','','2026-11-19T14:56:48+00:00',11490,4800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(135,23,-1,'venda','','2026-10-29T12:39:48+00:00',11490,4800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(136,23,-1,'venda','','2026-11-16T18:04:48+00:00',11990,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(137,23,-1,'venda','','2026-11-06T16:22:48+00:00',11990,4800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(138,23,-1,'venda','','2026-11-02T14:04:48+00:00',10990,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(139,23,-1,'venda','','2026-11-25T11:40:48+00:00',11490,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(140,23,-1,'venda','','2026-11-04T16:59:48+00:00',11990,4800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(141,24,9,'entrada','Estoque inicial (exemplo)','2026-10-23T18:43:48+00:00',NULL,4800,'',NULL,NULL);
INSERT INTO "movements" VALUES(142,24,-1,'venda','','2026-11-03T10:25:48+00:00',11490,4800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(143,24,-1,'venda','','2026-11-11T16:46:48+00:00',10990,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(144,24,-1,'venda','','2026-11-16T16:44:48+00:00',11490,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(145,24,-1,'venda','','2026-11-16T11:39:48+00:00',10990,4800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(146,24,-1,'venda','','2026-11-17T12:30:48+00:00',11990,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(147,25,10,'entrada','Estoque inicial (exemplo)','2026-10-23T18:43:48+00:00',NULL,4800,'',NULL,NULL);
INSERT INTO "movements" VALUES(148,25,-1,'venda','','2026-10-25T10:27:48+00:00',11990,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(149,25,-1,'venda','','2026-10-23T08:11:48+00:00',11990,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(150,25,-1,'venda','','2026-10-23T13:29:48+00:00',11490,4800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(151,25,-1,'venda','','2026-10-24T18:33:48+00:00',11990,4800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(152,25,-1,'venda','','2026-10-23T11:18:48+00:00',11990,4800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(153,25,-1,'venda','','2026-10-25T12:21:48+00:00',11490,4800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(154,26,4,'entrada','Estoque inicial (exemplo)','2026-10-23T18:43:48+00:00',NULL,4800,'',NULL,NULL);
INSERT INTO "movements" VALUES(155,26,-1,'venda','','2026-11-15T18:23:48+00:00',11990,4800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(156,26,-1,'venda','','2026-11-22T14:58:48+00:00',11990,4800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(157,27,9,'entrada','Estoque inicial (exemplo)','2026-10-20T18:43:48+00:00',NULL,5200,'',NULL,NULL);
INSERT INTO "movements" VALUES(158,27,-1,'venda','','2026-10-22T09:39:48+00:00',12990,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(159,27,-1,'venda','','2026-10-29T18:26:48+00:00',12990,5200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(160,27,-1,'venda','','2026-11-16T07:44:48+00:00',12990,5200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(161,27,-1,'venda','','2026-11-12T10:23:48+00:00',12990,5200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(162,28,12,'entrada','Estoque inicial (exemplo)','2026-10-20T18:43:48+00:00',NULL,5200,'',NULL,NULL);
INSERT INTO "movements" VALUES(163,28,-1,'venda','','2026-10-31T08:18:48+00:00',11990,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(164,28,-1,'venda','','2026-10-25T17:44:48+00:00',12490,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(165,28,-1,'venda','','2026-11-21T07:48:48+00:00',12990,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(166,28,-1,'venda','','2026-10-21T16:33:48+00:00',12490,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(167,28,-1,'venda','','2026-10-23T13:56:48+00:00',12990,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(168,28,-1,'venda','','2026-11-16T11:08:48+00:00',12490,5200,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(169,28,-1,'venda','','2026-10-24T17:30:48+00:00',11990,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(170,28,-1,'venda','','2026-11-11T12:55:48+00:00',12490,5200,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(171,29,14,'entrada','Estoque inicial (exemplo)','2026-10-16T18:43:48+00:00',NULL,2000,'',NULL,NULL);
INSERT INTO "movements" VALUES(172,29,-1,'venda','','2026-10-24T16:22:48+00:00',4990,2000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(173,29,-1,'venda','','2026-10-20T13:52:48+00:00',4990,2000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(174,29,-1,'venda','','2026-10-19T12:17:48+00:00',4990,2000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(175,29,-1,'venda','','2026-10-20T18:12:48+00:00',5990,2000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(176,29,-1,'venda','','2026-10-23T08:11:48+00:00',4990,2000,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(177,29,-1,'venda','','2026-10-22T17:26:48+00:00',5990,2000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(178,30,11,'entrada','Estoque inicial (exemplo)','2026-10-16T18:43:48+00:00',NULL,2000,'',NULL,NULL);
INSERT INTO "movements" VALUES(179,30,-1,'venda','','2026-10-19T13:49:48+00:00',5990,2000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(180,30,-1,'venda','','2026-10-18T09:12:48+00:00',5990,2000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(181,30,-1,'venda','','2026-10-17T11:15:48+00:00',5990,2000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(182,30,-1,'venda','','2026-10-23T10:00:48+00:00',5990,2000,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(183,30,-1,'venda','','2026-10-18T17:08:48+00:00',5990,2000,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(184,31,10,'entrada','Estoque inicial (exemplo)','2026-10-30T18:43:48+00:00',NULL,9500,'',NULL,NULL);
INSERT INTO "movements" VALUES(185,31,-1,'venda','','2026-11-24T07:58:48+00:00',19990,9500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(186,31,-1,'venda','','2026-11-05T14:10:48+00:00',19490,9500,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(187,31,-1,'venda','','2026-11-01T17:37:48+00:00',19990,9500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(188,32,11,'entrada','Estoque inicial (exemplo)','2026-10-26T18:43:48+00:00',NULL,6500,'',NULL,NULL);
INSERT INTO "movements" VALUES(189,32,-1,'venda','','2026-11-18T09:43:48+00:00',13990,6500,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(190,32,-1,'venda','','2026-11-16T11:26:48+00:00',13990,6500,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(191,32,-1,'venda','','2026-10-30T15:13:48+00:00',12990,6500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(192,32,-1,'venda','','2026-11-08T15:42:48+00:00',13490,6500,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(193,32,-1,'venda','','2026-11-05T14:40:48+00:00',13990,6500,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(194,33,16,'entrada','Estoque inicial (exemplo)','2026-10-07T18:43:48+00:00',NULL,1800,'',NULL,NULL);
INSERT INTO "movements" VALUES(195,33,-1,'venda','','2026-11-17T15:01:48+00:00',4490,1800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(196,33,-1,'venda','','2026-10-24T12:58:48+00:00',4490,1800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(197,33,-1,'venda','','2026-11-19T17:52:48+00:00',4990,1800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(198,33,-1,'venda','','2026-11-23T15:12:48+00:00',4990,1800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(199,33,-1,'venda','','2026-11-19T15:14:48+00:00',4990,1800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(200,33,-1,'venda','','2026-11-16T17:04:48+00:00',4490,1800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(201,33,-1,'venda','','2026-10-18T11:17:48+00:00',4990,1800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(202,34,10,'entrada','Estoque inicial (exemplo)','2026-10-07T18:43:48+00:00',NULL,1800,'',NULL,NULL);
INSERT INTO "movements" VALUES(203,34,-1,'venda','','2026-10-25T09:34:48+00:00',4490,1800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(204,34,-1,'venda','','2026-11-20T12:15:48+00:00',4990,1800,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(205,34,-1,'venda','','2026-10-23T16:22:48+00:00',4990,1800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(206,35,7,'entrada','Estoque inicial (exemplo)','2026-10-09T18:43:48+00:00',NULL,7800,'',NULL,NULL);
INSERT INTO "movements" VALUES(207,35,-1,'venda','','2026-11-13T13:22:48+00:00',17490,7800,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(208,35,-1,'venda','','2026-10-23T14:38:48+00:00',17990,7800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(209,36,5,'entrada','Estoque inicial (exemplo)','2026-10-09T18:43:48+00:00',NULL,7800,'',NULL,NULL);
INSERT INTO "movements" VALUES(210,36,-1,'venda','','2026-11-19T12:21:48+00:00',17990,7800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(211,36,-1,'venda','','2026-10-10T15:20:48+00:00',16990,7800,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(212,37,16,'entrada','Estoque inicial (exemplo)','2026-10-26T18:43:48+00:00',NULL,1700,'',NULL,NULL);
INSERT INTO "movements" VALUES(213,37,-1,'venda','','2026-11-02T11:42:48+00:00',3490,1700,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(214,37,-1,'venda','','2026-10-31T07:54:48+00:00',3490,1700,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(215,37,-1,'venda','','2026-11-13T18:14:48+00:00',3990,1700,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(216,37,-1,'venda','','2026-11-17T14:56:48+00:00',3990,1700,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(217,38,10,'entrada','Estoque inicial (exemplo)','2026-10-26T18:43:48+00:00',NULL,1700,'',NULL,NULL);
INSERT INTO "movements" VALUES(218,38,-1,'venda','','2026-11-17T13:04:48+00:00',3990,1700,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(219,38,-1,'venda','','2026-11-02T12:44:48+00:00',3990,1700,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(220,38,-1,'venda','','2026-11-25T08:45:48+00:00',3990,1700,'Loja física',NULL,NULL);
INSERT INTO "movements" VALUES(221,38,-1,'venda','','2026-10-30T15:37:48+00:00',3490,1700,'Instagram',NULL,NULL);
INSERT INTO "movements" VALUES(222,39,4,'entrada','Estoque inicial','2026-11-25T18:43:51+00:00',NULL,3000,'',NULL,NULL);
INSERT INTO "movements" VALUES(223,40,6,'entrada','Estoque inicial','2026-11-25T18:43:51+00:00',NULL,3000,'',NULL,NULL);
INSERT INTO "movements" VALUES(224,41,5,'entrada','Estoque inicial','2026-11-25T18:43:51+00:00',NULL,3000,'',NULL,NULL);
INSERT INTO "movements" VALUES(225,42,8,'entrada','Estoque inicial','2026-11-25T18:43:51+00:00',NULL,1800,'',NULL,NULL);
INSERT INTO "movements" VALUES(226,43,3,'entrada','Estoque inicial','2026-11-25T18:43:51+00:00',NULL,2500,'',NULL,NULL);
INSERT INTO "movements" VALUES(227,40,-2,'venda','','2026-11-25T18:43:51+00:00',8990,3000,'WhatsApp',NULL,NULL);
INSERT INTO "movements" VALUES(228,39,-1,'venda','Pedido #1','2026-11-25T18:43:51+00:00',8990,3000,'Loja online',NULL,1);
INSERT INTO "movements" VALUES(229,42,-1,'venda','Pedido #1','2026-11-25T18:43:51+00:00',5990,1800,'Loja online',NULL,1);
INSERT INTO "movements" VALUES(230,41,-2,'reserva','Pedido #2','2026-11-25T18:43:51+00:00',8990,3000,'Loja online',NULL,2);
INSERT INTO "movements" VALUES(231,43,-1,'reserva','Pedido #3','2026-11-25T18:43:51+00:00',7990,2500,'Loja online',NULL,3);
INSERT INTO "movements" VALUES(232,43,1,'cancelamento','Pedido #3','2026-11-25T18:43:51+00:00',NULL,NULL,'',NULL,3);
INSERT INTO "movements" VALUES(233,42,-2,'venda','Pedido #4','2026-11-25T18:43:51+00:00',5990,1800,'Loja online',NULL,4);
INSERT INTO "movements" VALUES(234,42,2,'devolucao','Pedido #4','2026-11-25T18:43:51+00:00',5990,1800,'Loja online',233,4);
INSERT INTO "movements" VALUES(235,39,-1,'reserva','Pedido #5','2026-11-25T18:43:51+00:00',8990,3000,'Loja online',NULL,5);
CREATE TABLE order_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT 'loja',
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
INSERT INTO "order_events" VALUES(1,1,'aguardando_pagamento','cliente','Pedido feito. Peças reservadas.','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(2,1,'pago','loja','Pagamento conferido pela loja.','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(3,1,'separando','loja','','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(4,1,'a_caminho','loja','','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(5,1,'entregue','loja','','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(6,1,'entregue','loja','Previsão de entrega: sexta, 20/11, à tarde. Quem entrega: Carlos. Chega à tarde','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(7,2,'aguardando_pagamento','cliente','Pedido feito. Peças reservadas.','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(8,3,'aguardando_pagamento','cliente','Pedido feito. Peças reservadas.','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(9,3,'cancelado','loja','Cliente desistiu','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(10,4,'aguardando_pagamento','cliente','Pedido feito. Peças reservadas.','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(11,4,'pago','loja','Pagamento conferido pela loja.','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(12,4,'separando','loja','','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(13,4,'a_caminho','loja','','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(14,4,'entregue','loja','','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(15,4,'entregue','cliente','Cliente pediu a devolução (direito de arrependimento). Motivo: Não serviu','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(16,4,'devolvido','loja','Devolução aceita','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(17,5,'aguardando_pagamento','cliente','Pedido feito. Peças reservadas.','2026-11-25T18:43:51+00:00');
INSERT INTO "order_events" VALUES(18,5,'aguardando_pagamento','cliente','Cliente avisou que pagou. A loja vai conferir.','2026-11-25T18:43:51+00:00');
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    variant_id INTEGER,
    product_id INTEGER,
    name TEXT NOT NULL,
    option_label TEXT NOT NULL,
    option_name TEXT NOT NULL DEFAULT 'Tamanho',
    sku TEXT NOT NULL DEFAULT '',
    photo TEXT NOT NULL DEFAULT '',
    qty INTEGER NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    unit_cost_cents INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "order_items" VALUES(1,1,39,15,'Camiseta Dever preta','P','Tamanho','ROU-0006-P','p15-aa-post.jpg',1,8990,3000);
INSERT INTO "order_items" VALUES(2,1,42,16,'Boné Dever','Único / Preto','Modelo','ACE-0003-UNICO-PRETO','p16-aa-post.jpg',1,5990,1800);
INSERT INTO "order_items" VALUES(3,2,41,15,'Camiseta Dever preta','G','Tamanho','ROU-0006-G','p15-aa-post.jpg',2,8990,3000);
INSERT INTO "order_items" VALUES(4,3,NULL,17,'Camiseta sem foto','M','Tamanho','ROU-0007-M','',1,7990,2500);
INSERT INTO "order_items" VALUES(5,4,42,16,'Boné Dever','Único / Preto','Modelo','ACE-0003-UNICO-PRETO','p16-aa-post.jpg',2,5990,1800);
INSERT INTO "order_items" VALUES(6,5,39,15,'Camiseta Dever preta','P','Tamanho','ROU-0006-P','p15-aa-post.jpg',1,8990,3000);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    delivery TEXT NOT NULL DEFAULT 'entrega',
    cep TEXT NOT NULL DEFAULT '',
    street TEXT NOT NULL DEFAULT '',
    number TEXT NOT NULL DEFAULT '',
    neighborhood TEXT NOT NULL DEFAULT '',
    complement TEXT NOT NULL DEFAULT '',
    subtotal_cents INTEGER NOT NULL,
    shipping_cents INTEGER NOT NULL DEFAULT 0,
    total_cents INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'aguardando_pagamento',
    paid_reported_at TEXT,
    paid_at TEXT,
    created_at TEXT NOT NULL
, courier TEXT NOT NULL DEFAULT '', eta_date TEXT NOT NULL DEFAULT '', eta_period TEXT NOT NULL DEFAULT '', customer_note TEXT NOT NULL DEFAULT '', city TEXT NOT NULL DEFAULT '', uf TEXT NOT NULL DEFAULT '', cep_checked INTEGER NOT NULL DEFAULT 0, return_requested_at TEXT, return_reason TEXT NOT NULL DEFAULT '');
INSERT INTO "orders" VALUES(1,'spHqsf-ogAysl6Tg','Maria Souza','5515988887777','entrega','18000000','Rua das Flores','120','Centro','',14980,1500,16480,'entregue',NULL,'2026-11-25T18:43:51+00:00','2026-11-25T18:43:51+00:00','Carlos Moto','2026-11-20','tarde','Chega à tarde','Sorocaba','SP',1,NULL,'');
INSERT INTO "orders" VALUES(2,'a9cJw-VwuWohaBqq','Maria Souza','5515988887777','entrega','18000000','Rua das Flores','120','Centro','',17980,1500,19480,'aguardando_pagamento',NULL,NULL,'2026-11-25T18:43:51+00:00','','','','','Sorocaba','SP',1,NULL,'');
INSERT INTO "orders" VALUES(3,'agFpNSKrH47xfYKA','Maria Souza','5515988887777','entrega','18000000','Rua das Flores','120','Centro','',7990,1500,9490,'cancelado',NULL,NULL,'2026-11-25T18:43:51+00:00','','','','','Sorocaba','SP',1,NULL,'');
INSERT INTO "orders" VALUES(4,'lNhImW8yOOdjYhpH','Maria Souza','5515988887777','entrega','18000000','Rua das Flores','120','Centro','',11980,1500,13480,'devolvido',NULL,'2026-11-25T18:43:51+00:00','2026-11-25T18:43:51+00:00','','','','','Sorocaba','SP',1,'2026-11-25T18:43:51+00:00','Não serviu');
INSERT INTO "orders" VALUES(5,'2nkeMvC9hnPhTWj1','Maria Souza','5515988887777','entrega','18000000','Rua das Flores','120','Centro','',8990,1500,10490,'aguardando_pagamento','2026-11-25T18:43:51+00:00',NULL,'2026-11-25T18:43:51+00:00','','','','','Sorocaba','SP',1,NULL,'');
CREATE TABLE photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    original TEXT NOT NULL,
    main TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
INSERT INTO "photos" VALUES(1,1,'p1-b68cd4-original.jpg','p1-b68cd4-post.jpg',0,'2026-11-25T18:43:49+00:00');
INSERT INTO "photos" VALUES(2,1,'p1-173a82-original.jpg','p1-173a82-post.jpg',1,'2026-11-25T18:43:49+00:00');
INSERT INTO "photos" VALUES(3,2,'p2-adf6bd-original.jpg','p2-adf6bd-post.jpg',0,'2026-11-25T18:43:49+00:00');
INSERT INTO "photos" VALUES(4,2,'p2-8f3115-original.jpg','p2-8f3115-post.jpg',1,'2026-11-25T18:43:49+00:00');
INSERT INTO "photos" VALUES(5,3,'p3-555063-original.jpg','p3-555063-post.jpg',0,'2026-11-25T18:43:49+00:00');
INSERT INTO "photos" VALUES(6,3,'p3-bf52a7-original.jpg','p3-bf52a7-post.jpg',1,'2026-11-25T18:43:49+00:00');
INSERT INTO "photos" VALUES(7,4,'p4-561855-original.jpg','p4-561855-post.jpg',0,'2026-11-25T18:43:49+00:00');
INSERT INTO "photos" VALUES(8,5,'p5-7bdf1e-original.jpg','p5-7bdf1e-post.jpg',0,'2026-11-25T18:43:50+00:00');
INSERT INTO "photos" VALUES(9,6,'p6-f77b16-original.jpg','p6-f77b16-post.jpg',0,'2026-11-25T18:43:50+00:00');
INSERT INTO "photos" VALUES(10,7,'p7-1d1514-original.jpg','p7-1d1514-post.jpg',0,'2026-11-25T18:43:50+00:00');
INSERT INTO "photos" VALUES(11,8,'p8-497c2f-original.jpg','p8-497c2f-post.jpg',0,'2026-11-25T18:43:50+00:00');
INSERT INTO "photos" VALUES(12,9,'p9-a312f3-original.jpg','p9-a312f3-post.jpg',0,'2026-11-25T18:43:50+00:00');
INSERT INTO "photos" VALUES(13,10,'p10-d36606-original.jpg','p10-d36606-post.jpg',0,'2026-11-25T18:43:50+00:00');
INSERT INTO "photos" VALUES(14,11,'p11-8d1258-original.jpg','p11-8d1258-post.jpg',0,'2026-11-25T18:43:50+00:00');
INSERT INTO "photos" VALUES(15,12,'p12-645105-original.jpg','p12-645105-post.jpg',0,'2026-11-25T18:43:51+00:00');
INSERT INTO "photos" VALUES(16,13,'p13-f9ad93-original.jpg','p13-f9ad93-post.jpg',0,'2026-11-25T18:43:51+00:00');
INSERT INTO "photos" VALUES(17,14,'p14-d784e9-original.jpg','p14-d784e9-post.jpg',0,'2026-11-25T18:43:51+00:00');
INSERT INTO "photos" VALUES(18,15,'p15-aa-original.jpg','p15-aa-post.jpg',0,'2026-11-25T18:43:51+00:00');
INSERT INTO "photos" VALUES(19,16,'p16-aa-original.jpg','p16-aa-post.jpg',0,'2026-11-25T18:43:51+00:00');
CREATE TABLE product_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    code TEXT NOT NULL,
    label1 TEXT NOT NULL DEFAULT 'Tamanho',
    label2 TEXT NOT NULL DEFAULT 'Cor'
);
INSERT INTO "product_types" VALUES(1,'Roupas','ROU','Tamanho','Cor');
INSERT INTO "product_types" VALUES(2,'Calçados','CAL','Número','Cor');
INSERT INTO "product_types" VALUES(3,'Acessórios','ACE','Modelo','Cor');
INSERT INTO "product_types" VALUES(4,'Eletrônicos','ELE','Modelo','Voltagem');
INSERT INTO "product_types" VALUES(5,'Beleza e cosméticos','BEL','Volume','Fragrância');
INSERT INTO "product_types" VALUES(6,'Alimentos e bebidas','ALI','Embalagem','Sabor');
INSERT INTO "product_types" VALUES(7,'Outros','OUT','Opção','Variação');
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT '',
    price_cents INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    photo_original TEXT NOT NULL DEFAULT '',
    photo_main TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
, type_id INTEGER NOT NULL DEFAULT 1, cost_cents INTEGER NOT NULL DEFAULT 0, supplier TEXT NOT NULL DEFAULT '', brand TEXT NOT NULL DEFAULT '', min_qty INTEGER NOT NULL DEFAULT -1, is_demo INTEGER NOT NULL DEFAULT 0, code TEXT NOT NULL DEFAULT '');
INSERT INTO "products" VALUES(1,'Camiseta básica algodão','Algodão macio, caimento reto.','Camisetas',7990,1,'p1-b68cd4-original.jpg','p1-b68cd4-post.jpg','2026-10-18T18:43:48+00:00',1,3200,'Fornecedor exemplo','Marca exemplo',-1,1,'ROU-0001');
INSERT INTO "products" VALUES(2,'Camiseta oversized','Modelagem ampla, tecido encorpado.','Camisetas',9990,1,'p2-adf6bd-original.jpg','p2-adf6bd-post.jpg','2026-10-10T18:43:48+00:00',1,4100,'Fornecedor exemplo','Marca exemplo',-1,1,'ROU-0002');
INSERT INTO "products" VALUES(3,'Vestido midi liso','Corte midi, tecido leve.','Vestidos',18990,1,'p3-555063-original.jpg','p3-555063-post.jpg','2026-10-15T18:43:48+00:00',1,8200,'Fornecedor exemplo','Marca exemplo',-1,1,'ROU-0003');
INSERT INTO "products" VALUES(4,'Calça jeans reta','Jeans com elastano, cintura média.','Calças',15990,1,'p4-561855-original.jpg','p4-561855-post.jpg','2026-10-22T18:43:48+00:00',1,7000,'Fornecedor exemplo','Marca exemplo',-1,1,'ROU-0004');
INSERT INTO "products" VALUES(5,'Jaqueta jeans','Lavagem média, forro leve.','Casacos',22990,1,'p5-7bdf1e-original.jpg','p5-7bdf1e-post.jpg','2026-10-06T18:43:48+00:00',1,10500,'Fornecedor exemplo','Marca exemplo',-1,1,'ROU-0005');
INSERT INTO "products" VALUES(6,'Tênis casual branco','Solado macio, couro sintético.','Tênis',24990,1,'p6-f77b16-original.jpg','p6-f77b16-post.jpg','2026-10-30T18:43:48+00:00',2,11800,'Fornecedor exemplo','Marca exemplo',-1,1,'CAL-0001');
INSERT INTO "products" VALUES(7,'Sandália rasteira','Tiras ajustáveis.','Sandálias',11990,1,'p7-1d1514-original.jpg','p7-1d1514-post.jpg','2026-10-23T18:43:48+00:00',2,4800,'Fornecedor exemplo','Marca exemplo',-1,1,'CAL-0002');
INSERT INTO "products" VALUES(8,'Bolsa tiracolo','Alça regulável, dois compartimentos.','Bolsas',12990,1,'p8-497c2f-original.jpg','p8-497c2f-post.jpg','2026-10-20T18:43:48+00:00',3,5200,'Fornecedor exemplo','Marca exemplo',-1,1,'ACE-0001');
INSERT INTO "products" VALUES(9,'Boné aba curva','Ajuste traseiro.','Bonés',5990,1,'p9-a312f3-original.jpg','p9-a312f3-post.jpg','2026-10-16T18:43:48+00:00',3,2000,'Fornecedor exemplo','Marca exemplo',-1,1,'ACE-0002');
INSERT INTO "products" VALUES(10,'Fone de ouvido bluetooth','Bateria de até 20 horas.','Áudio',19990,1,'p10-d36606-original.jpg','p10-d36606-post.jpg','2026-10-30T18:43:48+00:00',4,9500,'Fornecedor exemplo','Marca exemplo',-1,1,'ELE-0001');
INSERT INTO "products" VALUES(11,'Carregador portátil 10.000 mAh','Duas saídas USB.','Acessórios de celular',13990,1,'p11-8d1258-original.jpg','p11-8d1258-post.jpg','2026-10-26T18:43:48+00:00',4,6500,'Fornecedor exemplo','Marca exemplo',-1,1,'ELE-0002');
INSERT INTO "products" VALUES(12,'Hidratante corporal','Hidratação por 24 horas.','Cuidados com a pele',4990,1,'p12-645105-original.jpg','p12-645105-post.jpg','2026-10-07T18:43:48+00:00',5,1800,'Fornecedor exemplo','Marca exemplo',-1,1,'BEL-0001');
INSERT INTO "products" VALUES(13,'Perfume floral','Fragrância floral suave.','Perfumes',17990,1,'p13-f9ad93-original.jpg','p13-f9ad93-post.jpg','2026-10-09T18:43:48+00:00',5,7800,'Fornecedor exemplo','Marca exemplo',-1,1,'BEL-0002');
INSERT INTO "products" VALUES(14,'Café especial em grãos','Grãos selecionados, torra média.','Cafés',3990,1,'p14-d784e9-original.jpg','p14-d784e9-post.jpg','2026-10-26T18:43:48+00:00',6,1700,'Fornecedor exemplo','Marca exemplo',-1,1,'ALI-0001');
INSERT INTO "products" VALUES(15,'Camiseta Dever preta','Descrição de Camiseta Dever preta','Camisetas',8990,1,'p15-aa-original.jpg','p15-aa-post.jpg','2026-11-25T18:43:51+00:00',1,3000,'Fornecedor X','Dever',-1,0,'ROU-0006');
INSERT INTO "products" VALUES(16,'Boné Dever','Descrição de Boné Dever','Bonés',5990,1,'p16-aa-original.jpg','p16-aa-post.jpg','2026-11-25T18:43:51+00:00',3,1800,'Fornecedor X','Dever',-1,0,'ACE-0003');
INSERT INTO "products" VALUES(17,'Camiseta sem foto','Descrição de Camiseta sem foto','Camisetas',7990,1,'','','2026-11-25T18:43:51+00:00',1,2500,'Fornecedor X','Dever',1,0,'ROU-0007');
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '');
INSERT INTO "settings" VALUES('store_name','Dever');
INSERT INTO "settings" VALUES('city','Sorocaba');
INSERT INTO "settings" VALUES('whatsapp','5515999991234');
INSERT INTO "settings" VALUES('instagram','dever_felps');
INSERT INTO "settings" VALUES('public_url','');
INSERT INTO "settings" VALUES('low_stock','2');
INSERT INTO "settings" VALUES('accent','#1a1a1a');
INSERT INTO "settings" VALUES('banner_title','Coleção');
INSERT INTO "settings" VALUES('banner_text','');
INSERT INTO "settings" VALUES('policy','');
INSERT INTO "settings" VALUES('pix_key','52998224725');
INSERT INTO "settings" VALUES('pix_name','Felipe Souza');
INSERT INTO "settings" VALUES('delivery_fee','1500');
INSERT INTO "settings" VALUES('pickup_address','');
INSERT INTO "settings" VALUES('pickup_enabled','0');
INSERT INTO "settings" VALUES('pix_key_type','cpf');
INSERT INTO "settings" VALUES('seller_name','Felipe Souza');
INSERT INTO "settings" VALUES('seller_doc','52998224725');
INSERT INTO "settings" VALUES('seller_address','Rua A, 10, Sorocaba/SP');
INSERT INTO "settings" VALUES('seller_email','contato@dever.com.br');
INSERT INTO "settings" VALUES('hours','');
INSERT INTO "settings" VALUES('delivery_eta','');
INSERT INTO "settings" VALUES('about','Roupas com identidade.');
INSERT INTO "settings" VALUES('delivery_city_only','0');
INSERT INTO "settings" VALUES('reserve_hours','24');
CREATE TABLE variants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    size TEXT NOT NULL DEFAULT 'Único',
    color TEXT NOT NULL DEFAULT '',
    qty INTEGER NOT NULL DEFAULT 0 CHECK (qty >= 0)
, sku TEXT NOT NULL DEFAULT '');
INSERT INTO "variants" VALUES(1,1,'P','',6,'ROU-0001-P');
INSERT INTO "variants" VALUES(2,1,'M','',10,'ROU-0001-M');
INSERT INTO "variants" VALUES(3,1,'G','',8,'ROU-0001-G');
INSERT INTO "variants" VALUES(4,1,'GG','',3,'ROU-0001-GG');
INSERT INTO "variants" VALUES(5,2,'P','',3,'ROU-0002-P');
INSERT INTO "variants" VALUES(6,2,'M','',6,'ROU-0002-M');
INSERT INTO "variants" VALUES(7,2,'G','',5,'ROU-0002-G');
INSERT INTO "variants" VALUES(8,3,'P','',4,'ROU-0003-P');
INSERT INTO "variants" VALUES(9,3,'M','',5,'ROU-0003-M');
INSERT INTO "variants" VALUES(10,3,'G','',3,'ROU-0003-G');
INSERT INTO "variants" VALUES(11,4,'38','',3,'ROU-0004-38');
INSERT INTO "variants" VALUES(12,4,'40','',5,'ROU-0004-40');
INSERT INTO "variants" VALUES(13,4,'42','',4,'ROU-0004-42');
INSERT INTO "variants" VALUES(14,4,'44','',2,'ROU-0004-44');
INSERT INTO "variants" VALUES(15,5,'P','',2,'ROU-0005-P');
INSERT INTO "variants" VALUES(16,5,'M','',3,'ROU-0005-M');
INSERT INTO "variants" VALUES(17,5,'G','',2,'ROU-0005-G');
INSERT INTO "variants" VALUES(18,6,'37','',2,'CAL-0001-37');
INSERT INTO "variants" VALUES(19,6,'38','',4,'CAL-0001-38');
INSERT INTO "variants" VALUES(20,6,'39','',5,'CAL-0001-39');
INSERT INTO "variants" VALUES(21,6,'40','',4,'CAL-0001-40');
INSERT INTO "variants" VALUES(22,6,'41','',3,'CAL-0001-41');
INSERT INTO "variants" VALUES(23,7,'35','',3,'CAL-0002-35');
INSERT INTO "variants" VALUES(24,7,'36','',4,'CAL-0002-36');
INSERT INTO "variants" VALUES(25,7,'37','',4,'CAL-0002-37');
INSERT INTO "variants" VALUES(26,7,'38','',2,'CAL-0002-38');
INSERT INTO "variants" VALUES(27,8,'Único','Preta',5,'ACE-0001-UNICO-PRETA');
INSERT INTO "variants" VALUES(28,8,'Único','Caramelo',4,'ACE-0001-UNICO-CARAMELO');
INSERT INTO "variants" VALUES(29,9,'Único','Preto',8,'ACE-0002-UNICO-PRETO');
INSERT INTO "variants" VALUES(30,9,'Único','Bege',6,'ACE-0002-UNICO-BEGE');
INSERT INTO "variants" VALUES(31,10,'Padrão','Bivolt',7,'ELE-0001-PADRAO-BIVOLT');
INSERT INTO "variants" VALUES(32,11,'10.000 mAh','Bivolt',6,'ELE-0002-10000MAH-BIVOLT');
INSERT INTO "variants" VALUES(33,12,'200 ml','Lavanda',9,'BEL-0001-200ML-LAVANDA');
INSERT INTO "variants" VALUES(34,12,'200 ml','Amêndoas',7,'BEL-0001-200ML-AMENDOAS');
INSERT INTO "variants" VALUES(35,13,'50 ml','Floral',5,'BEL-0002-50ML-FLORAL');
INSERT INTO "variants" VALUES(36,13,'100 ml','Floral',3,'BEL-0002-100ML-FLORAL');
INSERT INTO "variants" VALUES(37,14,'250 g','Torra média',12,'ALI-0001-250G-TORRAMED');
INSERT INTO "variants" VALUES(38,14,'500 g','Torra média',6,'ALI-0001-500G-TORRAMED');
INSERT INTO "variants" VALUES(39,15,'P','',2,'ROU-0006-P');
INSERT INTO "variants" VALUES(40,15,'M','',4,'ROU-0006-M');
INSERT INTO "variants" VALUES(41,15,'G','',3,'ROU-0006-G');
INSERT INTO "variants" VALUES(42,16,'Único','Preto',7,'ACE-0003-UNICO-PRETO');
INSERT INTO "variants" VALUES(43,17,'M','',3,'ROU-0007-M');
CREATE INDEX idx_items_order ON order_items(order_id);
CREATE INDEX idx_events_order ON order_events(order_id);
CREATE INDEX idx_photos_product ON photos(product_id);
CREATE INDEX idx_variants_product ON variants(product_id);
CREATE INDEX idx_movements_variant ON movements(variant_id);
CREATE UNIQUE INDEX idx_products_code ON products(code) WHERE code != '';
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('product_types',7);
INSERT INTO "sqlite_sequence" VALUES('photos',19);
INSERT INTO "sqlite_sequence" VALUES('products',17);
INSERT INTO "sqlite_sequence" VALUES('variants',43);
INSERT INTO "sqlite_sequence" VALUES('movements',235);
INSERT INTO "sqlite_sequence" VALUES('orders',5);
INSERT INTO "sqlite_sequence" VALUES('order_items',6);
INSERT INTO "sqlite_sequence" VALUES('order_events',18);
COMMIT;