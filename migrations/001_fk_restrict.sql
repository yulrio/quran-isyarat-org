-- Cegah penghapusan label, kata, atau judul yang masih dipakai.
-- Sebelumnya ON DELETE CASCADE: baris frame/video ikut terhapus.
-- Untuk MySQL 8 dan MariaDB. Cadangkan database dulu, jalankan sekali:
--   mysql -u <user> -p db_isyarah < migrations/001_fk_restrict.sql
-- Nama constraint lama bisa dicek dengan SHOW CREATE TABLE frame; dan video;
ALTER TABLE frame
  DROP FOREIGN KEY frame_ibfk_2,
  DROP FOREIGN KEY frame_ibfk_3,
  ADD CONSTRAINT fk_frame_label_restrict FOREIGN KEY (label_id) REFERENCES label (id) ON DELETE RESTRICT,
  ADD CONSTRAINT fk_frame_word_restrict FOREIGN KEY (word_id) REFERENCES word (id) ON DELETE RESTRICT;

ALTER TABLE video
  DROP FOREIGN KEY video_ibfk_1,
  ADD CONSTRAINT fk_video_title_restrict FOREIGN KEY (title_id) REFERENCES title (id) ON DELETE RESTRICT;
