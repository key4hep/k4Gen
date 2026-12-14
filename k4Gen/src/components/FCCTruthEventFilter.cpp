#include <Gaudi/Accumulators.h>
#include <Gaudi/PluginService.h>
#include <Gaudi/Property.h>
#include <GaudiKernel/MsgStream.h>
#include <edm4hep/MCParticleCollection.h>
#include <k4FWCore/FilterPredicate.h>

#include <cmath>
#include <stdexcept>
#include <string>

/**
 * @brief Select complete generator events before downstream simulation.
 *
 * Steering supplies cut values. The selection is compiled with the plugin.
 * @author Pantelis Kontaxakis
 */
class FCCTruthEventFilter final : public k4FWCore::FilterPredicate<bool(const edm4hep::MCParticleCollection&)> {
  using Base = k4FWCore::FilterPredicate<bool(const edm4hep::MCParticleCollection&)>;
  enum class Mode { Particle, DaughterPair, All, None };

public:
  FCCTruthEventFilter(const std::string& name, ISvcLocator* svcLoc)
      : Base(name, svcLoc, KeyValue("InputCollection", {"MCParticles"})) {}

  StatusCode initialize() override {
    const auto sc = Base::initialize();
    if (sc.isFailure()) {
      return sc;
    }

    const auto& mode = m_modeName.value();
    if (mode == "Particle") {
      m_mode = Mode::Particle;
    } else if (mode == "DaughterPair") {
      m_mode = Mode::DaughterPair;
    } else if (mode == "All") {
      m_mode = Mode::All;
    } else if (mode == "None") {
      m_mode = Mode::None;
    } else {
      error() << "Invalid Mode '" << mode << "'. Choose Particle, DaughterPair, All or None." << endmsg;
      return StatusCode::FAILURE;
    }

    if (m_mode == Mode::Particle || m_mode == Mode::DaughterPair) {
      if (m_absPdgId.value() <= 0) {
        error() << "AbsPdgId must be positive for " << mode << endmsg;
        return StatusCode::FAILURE;
      }
    } else if (m_absPdgId.value() != 0) {
      error() << "AbsPdgId is only valid for Particle or DaughterPair" << endmsg;
      return StatusCode::FAILURE;
    }

    if (m_mode == Mode::Particle) {
      if (!std::isfinite(m_minPt.value()) || m_minPt.value() < 0.) {
        error() << "MinPt must be finite and non-negative (GeV)" << endmsg;
        return StatusCode::FAILURE;
      }
      if (m_status.value() < 0 || m_minCount.value() < 1) {
        error() << "Particle requires GeneratorStatus >= 0 and MinCount >= 1" << endmsg;
        return StatusCode::FAILURE;
      }
    } else if (m_status.value() != -1 || m_minPt.value() != 0. || m_minCount.value() != 1) {
      error() << "GeneratorStatus, MinPt and MinCount are only valid for Particle" << endmsg;
      return StatusCode::FAILURE;
    }

    if (m_mode == Mode::DaughterPair ? m_parentAbsPdgId.value() <= 0 : m_parentAbsPdgId.value() != 0) {
      error() << "Set a positive ParentAbsPdgId only for DaughterPair" << endmsg;
      return StatusCode::FAILURE;
    }
    return StatusCode::SUCCESS;
  }

  bool operator()(const edm4hep::MCParticleCollection& particles) const override {
    ++m_seen;
    const bool accepted = passes(particles);
    if (accepted) {
      ++m_accepted;
    }
    return accepted;
  }

  StatusCode finalize() override {
    info() << "FCC filter counts: seen=" << m_seen.value() << " accepted=" << m_accepted.value() << endmsg;
    return Base::finalize();
  }

private:
  static bool matches(int pdg, int absId) { return pdg == absId || pdg == -absId; }

  bool passes(const edm4hep::MCParticleCollection& particles) const {
    switch (m_mode) {
    case Mode::All:
      return true;
    case Mode::None:
      return false;
    case Mode::Particle:
      return hasParticles(particles, m_absPdgId.value(), m_status.value(), m_minPt.value(), m_minCount.value());
    case Mode::DaughterPair:
      return hasDaughterPair(particles, m_parentAbsPdgId.value(), m_absPdgId.value());
    }
    return false;
  }

  static bool hasParticles(const edm4hep::MCParticleCollection& particles, int absId, int status, double minPt,
                           int minCount) {
    int count = 0;
    for (const auto& particle : particles) {
      if (!matches(particle.getPDG(), absId) || particle.getGeneratorStatus() != status) {
        continue;
      }
      const auto p = particle.getMomentum();
      const double pt = std::hypot(p.x, p.y);
      if (!std::isfinite(pt) || pt < minPt) {
        continue;
      }
      if (++count >= minCount) {
        return true;
      }
    }
    return false;
  }

  static bool hasDaughterPair(const edm4hep::MCParticleCollection& particles, int parentId, int daughterId) {
    for (const auto& parent : particles) {
      if (!matches(parent.getPDG(), parentId)) {
        continue;
      }
      // Both direct daughters must belong to this parent. Additional daughters are allowed.
      bool positive = false;
      bool negative = false;
      for (const auto& daughter : parent.getDaughters()) {
        if (!daughter.isAvailable()) {
          throw std::runtime_error("FCCTruthEventFilter: unavailable direct daughter in MCParticles");
        }
        const int pdg = daughter.getPDG();
        positive = positive || pdg == daughterId;
        negative = negative || pdg == -daughterId;
        if (positive && negative) {
          return true;
        }
      }
    }
    return false;
  }

  Gaudi::Property<std::string> m_modeName{this, "Mode", "", "Particle, DaughterPair, All or None"};
  Gaudi::Property<int> m_absPdgId{this, "AbsPdgId", 0, "Absolute particle or daughter PDG ID"};
  Gaudi::Property<int> m_status{this, "GeneratorStatus", -1, "Required generator status for Particle"};
  Gaudi::Property<double> m_minPt{this, "MinPt", 0., "Inclusive transverse momentum threshold in GeV for Particle"};
  Gaudi::Property<int> m_minCount{this, "MinCount", 1, "Minimum number of matching particles for Particle"};
  Gaudi::Property<int> m_parentAbsPdgId{this, "ParentAbsPdgId", 0, "Absolute parent PDG ID for DaughterPair"};

  Mode m_mode{Mode::None};
  mutable Gaudi::Accumulators::Counter<> m_seen{this, "Events examined"};
  mutable Gaudi::Accumulators::Counter<> m_accepted{this, "Events accepted"};
};

DECLARE_COMPONENT(FCCTruthEventFilter)
