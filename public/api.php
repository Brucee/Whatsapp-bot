<?php

declare(strict_types=1);

require __DIR__ . '/config.php';

$pdo = db();
$action = $_GET['action'] ?? 'state';

if ($action === 'state') {
    $settings = $pdo->query('SELECT key, value FROM settings ORDER BY key')->fetchAll();
    $messages = $pdo->query(
        'SELECT * FROM (
            SELECT * FROM messages WHERE visible = 1 AND body <> "" ORDER BY id DESC LIMIT 80
         ) ORDER BY id ASC'
    )->fetchAll();
    $drafts = $pdo->query(
        'SELECT * FROM (
            SELECT * FROM drafts WHERE response <> "" ORDER BY id DESC LIMIT 30
         ) ORDER BY id ASC'
    )->fetchAll();
    $events = $pdo->query(
        'SELECT * FROM events ORDER BY id DESC LIMIT 20'
    )->fetchAll();

    json_response([
        'settings' => $settings,
        'messages' => $messages,
        'drafts' => $drafts,
        'events' => $events,
    ]);
    exit;
}

if ($action === 'setting' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $payload = json_decode(file_get_contents('php://input'), true, flags: JSON_THROW_ON_ERROR);
    $key = (string) ($payload['key'] ?? '');
    $value = (string) ($payload['value'] ?? '');

    if ($key === '') {
        http_response_code(422);
        json_response(['error' => 'Missing setting key']);
        exit;
    }

    $stmt = $pdo->prepare(
        'INSERT INTO settings (key, value) VALUES (:key, :value)
         ON CONFLICT(key) DO UPDATE SET value = excluded.value'
    );
    $stmt->execute(['key' => $key, 'value' => $value]);
    json_response(['ok' => true]);
    exit;
}

http_response_code(404);
json_response(['error' => 'Unknown action']);
