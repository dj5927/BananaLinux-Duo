// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
#include <sys/ioctl.h>
#include <drm/drm.h>
#include <drm/drm_mode.h>

namespace sm_saturn {
template<class Query> bool upper(Query query) {
    drm_mode_card_res res{};
    uint32_t connector=0;
    if (!query(DRM_IOCTL_MODE_GETRESOURCES,&res) || res.count_connectors!=1) return false;
    res.connector_id_ptr=reinterpret_cast<uintptr_t>(&connector);
    res.count_fbs=res.count_crtcs=res.count_encoders=0;
    if (!query(DRM_IOCTL_MODE_GETRESOURCES,&res) || res.count_connectors!=1 || !connector) return false;
    drm_mode_get_connector c{};
    c.connector_id=connector;
    if (!query(DRM_IOCTL_MODE_GETCONNECTOR,&c) || c.connection!=1 ||
        c.connector_type!=DRM_MODE_CONNECTOR_DSI || c.connector_type_id!=1 || !c.encoder_id) return false;
    drm_mode_get_encoder e{};
    e.encoder_id=c.encoder_id;
    if (!query(DRM_IOCTL_MODE_GETENCODER,&e) || !e.crtc_id) return false;
    drm_mode_crtc cr{};
    cr.crtc_id=e.crtc_id;
    if (!query(DRM_IOCTL_MODE_GETCRTC,&cr) || !cr.mode_valid ||
        cr.mode.hdisplay!=1080 || cr.mode.vdisplay!=1920) return false;
    drm_mode_get_lease lease{};
    uint32_t ids[4]{};
    lease.objects_ptr=reinterpret_cast<uintptr_t>(ids);
    lease.count_objects=4;
    if (!query(DRM_IOCTL_MODE_GET_LEASE,&lease) || lease.count_objects<3 || lease.count_objects>4) return false;
    bool output=false, controller=false;
    for (unsigned i=0; i<lease.count_objects; ++i) {
        if (!ids[i]) return false;
        for (unsigned j=0; j<i; ++j) if (ids[i]==ids[j]) return false;
        if (ids[i]==connector) output=true;
        else if (ids[i]==e.crtc_id) controller=true;
        else {
            drm_mode_get_plane plane{};
            plane.plane_id=ids[i];
            if (!query(DRM_IOCTL_MODE_GETPLANE,&plane) ||
                (plane.crtc_id && plane.crtc_id!=e.crtc_id)) return false;
        }
    }
    return output && controller;
}
}
